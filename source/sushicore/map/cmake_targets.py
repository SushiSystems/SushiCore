# cmake_targets.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads the targets one CMakeLists.txt declares and the dependencies it gives them."""

from __future__ import annotations

import posixpath
import re
from collections.abc import Iterable
from dataclasses import dataclass
from typing import final

from .cmake_script import Argument, CMakeScript, Command
from .model import Location, ModuleKind


K_DEPENDENCY_KEYWORD = re.compile(
    r"^(PUBLIC_|PRIVATE_|INTERFACE_)?(DEPENDS|DEPENDENCIES|LINK|LINKS|LINK_LIBRARIES|LIBRARIES|DEPS)$"
)
K_KEYWORD = re.compile(r"^[A-Z][A-Z0-9_]*$")
K_WRAPPER = re.compile(r"^\w+_add_\w+$")
K_LINK_COMMAND = re.compile(r"^(target_link_libraries|\w+_link)$")
K_VARIABLE = re.compile(r"\$\{(\w+)\}")
K_PROGRAM_WORDS = re.compile(r"program|executable|application|probe|benchmark|tool|example")
K_TEST_FOLDERS = frozenset({"tests", "test"})
K_VISIBILITY = {"PUBLIC": True, "INTERFACE": True, "PRIVATE": False}
K_LINK_QUALIFIERS = frozenset({"debug", "optimized", "general"})


@dataclass(frozen=True, slots=True)
class DeclaredTarget:
    """Holds one target declaration; `short_name` is the name other modules depend on it by."""

    name: str
    short_name: str
    kind: ModuleKind
    where: Location


@dataclass(frozen=True, slots=True)
class DeclaredLink:
    """Holds one dependency as written: who asks, for what name, and on which line."""

    owner: str
    wanted: str
    public: bool
    where: Location


@dataclass(frozen=True, slots=True)
class CMakeDeclarations:
    """Holds what one CMakeLists.txt declares, with names still unresolved."""

    targets: tuple[DeclaredTarget, ...]
    links: tuple[DeclaredLink, ...]
    aliases: dict[str, str]


@final
class CMakeTargetReader:
    """Reads plain CMake targets and the `<prefix>_add_<kind>(NAME ...)` wrappers of the Sushi stack."""

    def read(self, path: str, text: str) -> CMakeDeclarations:
        """Returns the declarations of the file at *path*, a repository-relative path."""
        targets: list[DeclaredTarget] = []
        links: list[DeclaredLink] = []
        aliases: dict[str, str] = {}
        variables: dict[str, list[str]] = {}
        loops: list[tuple[str, list[str]]] = []
        in_tests = not K_TEST_FOLDERS.isdisjoint(posixpath.dirname(path).split("/"))
        for command in CMakeScript(text).commands():
            if command.name == "foreach":
                loops.append(self._loop(command, variables))
                continue
            if command.name == "endforeach":
                if loops:
                    loops.pop()
                continue
            arguments = list(self._expand(command.arguments, variables))
            if not arguments:
                continue
            words = [argument.text for argument in arguments]
            if command.name == "set":
                values = words[1:]
                for stop in ("CACHE", "PARENT_SCOPE"):
                    if stop in values:
                        values = values[: values.index(stop)]
                variables[words[0]] = values
            elif command.name == "list" and words[0] == "APPEND" and len(words) > 1:
                variables.setdefault(words[1], []).extend(words[2:])
            elif command.name in ("add_library", "add_executable"):
                name = words[0]
                if "ALIAS" in words:
                    aliases[name] = words[-1]
                elif "IMPORTED" not in words and "$" not in name:
                    program = command.name == "add_executable"
                    kind = self._kind(in_tests, program)
                    targets.append(DeclaredTarget(name, name, kind, Location(path, command.line)))
            elif K_LINK_COMMAND.match(command.name):
                for owner in dict(loops).get(words[0].strip("${}"), [words[0]]):
                    links.extend(self._links(path, owner, arguments[1:], every_word=True))
            elif K_WRAPPER.match(command.name):
                target = self._wrapped(path, command, words, in_tests)
                if target is not None:
                    targets.append(target)
                    if target.kind is not ModuleKind.TEST:
                        prefix = command.name.split("_add_", 1)[0]
                        aliases[f"{prefix}_{target.short_name}"] = target.name
                    links.extend(self._links(path, target.name, arguments, every_word=False))
        return CMakeDeclarations(tuple(targets), tuple(links), aliases)

    def _expand(
        self, arguments: Iterable[Argument], variables: dict[str, list[str]]
    ) -> Iterable[Argument]:
        """Yields the arguments with the variables this file has set substituted."""
        for argument in arguments:
            whole = K_VARIABLE.fullmatch(argument.text)
            if whole and whole.group(1) in variables:
                for value in variables[whole.group(1)]:
                    yield Argument(value, argument.line)
                continue
            text = K_VARIABLE.sub(
                lambda match: " ".join(variables.get(match.group(1), [match.group()])),
                argument.text,
            )
            for part in text.split(";"):
                if part:
                    yield Argument(part, argument.line)

    def _loop(
        self, command: Command, variables: dict[str, list[str]]
    ) -> tuple[str, list[str]]:
        """Returns the variable a `foreach` call binds and the values this file can see it take."""
        words = [argument.text for argument in command.arguments]
        if not words:
            return "", []
        if words[1:3] == ["IN", "LISTS"]:
            return words[0], [value for name in words[3:] for value in variables.get(name, [])]
        rest = words[3:] if words[1:3] == ["IN", "ITEMS"] else words[1:]
        return words[0], [word for word in rest if "$" not in word]

    def _kind(self, in_tests: bool, program: bool) -> ModuleKind:
        """Returns the kind of a target from where it is declared and what it produces."""
        if in_tests:
            return ModuleKind.TEST
        return ModuleKind.PROGRAM if program else ModuleKind.LIBRARY

    def _wrapped(
        self, path: str, command: Command, words: list[str], in_tests: bool
    ) -> DeclaredTarget | None:
        """Returns the target a wrapper call declares, or None when the call names none."""
        if "NAME" in words and words.index("NAME") + 1 < len(words):
            short = words[words.index("NAME") + 1]
        elif not K_KEYWORD.match(words[0]) and any(
            K_DEPENDENCY_KEYWORD.match(word) or word == "SOURCES" for word in words
        ):
            short = words[0]
        else:
            return None
        if "$" in short:
            return None
        is_test = in_tests or "test" in command.name
        kind = self._kind(is_test, bool(K_PROGRAM_WORDS.search(command.name)))
        name = f"{short} (test)" if kind is ModuleKind.TEST else short
        return DeclaredTarget(name, short, kind, Location(path, command.line))

    def _links(
        self, path: str, owner: str, arguments: list[Argument], *, every_word: bool
    ) -> Iterable[DeclaredLink]:
        """Yields the dependencies in *arguments*; a wrapper's count only after a dependency keyword."""
        reading = every_word
        public = True
        for argument in arguments:
            word = argument.text
            keyword = K_DEPENDENCY_KEYWORD.match(word)
            if keyword:
                reading = True
                public = keyword.group(1) != "PRIVATE_" and keyword.group(2) not in ("LINK", "LINKS")
            elif word in K_VISIBILITY:
                public = K_VISIBILITY[word]
            elif K_KEYWORD.match(word):
                reading = every_word
            elif reading and word not in K_LINK_QUALIFIERS and not word.startswith(("-", "$")):
                if "${" not in word:
                    yield DeclaredLink(owner, word, public, Location(path, argument.line))
