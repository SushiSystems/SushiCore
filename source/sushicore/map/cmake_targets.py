# cmake_targets.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads the targets one CMakeLists.txt declares and the dependencies it gives them."""

from __future__ import annotations

import posixpath
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import final

from .cmake_script import Argument, CMakeScript, Command
from .model import Location, ModuleKind
from .script_variables import ScriptVariables


K_DEPENDENCY_KEYWORD = re.compile(
    r"^(PUBLIC_|PRIVATE_|INTERFACE_|COMPILE_ONLY_)?"
    r"(DEPENDS|DEPENDENCIES|LINK|LINKS|LINK_LIBRARIES|LIBRARIES|DEPS)$"
)
K_COMPILE_ONLY = re.compile(r"^\$<COMPILE_ONLY:([^$<>]+)>$")
K_TARGET_INCLUDE_ROOTS = re.compile(r"^\$<TARGET_PROPERTY:([^$<>,]+),INTERFACE_INCLUDE_DIRECTORIES>$")
K_BUILD_INTERFACE = re.compile(r"^\$<BUILD_INTERFACE:(.+)>$")
K_ROOT_VARIABLES = ("${CMAKE_SOURCE_DIR}", "${PROJECT_SOURCE_DIR}")
K_FOLDER_VARIABLES = ("${CMAKE_CURRENT_SOURCE_DIR}", "${CMAKE_CURRENT_LIST_DIR}")
K_INTERNALS = re.compile(r"^(\w+)_add_module_internals$")
#: What each command of a condition does to the variables read so far.
K_BRANCHES = {
    "if": ScriptVariables.open_condition,
    "elseif": ScriptVariables.next_branch,
    "else": ScriptVariables.next_branch,
    "endif": ScriptVariables.close_condition,
}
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
    interface: bool = False


@dataclass(frozen=True, slots=True)
class DeclaredIncludeRoot:
    """Holds one include directory a target hands to whoever links it, from the repository root."""

    owner: str
    directory: str


@dataclass(frozen=True, slots=True)
class DeclaredLink:
    """Holds one dependency as written: who asks, for what name, and on which line."""

    owner: str
    wanted: str
    public: bool
    where: Location
    headers_only: bool = False


@dataclass(frozen=True, slots=True)
class CMakeDeclarations:
    """Holds what one CMakeLists.txt declares, with names still unresolved."""

    targets: tuple[DeclaredTarget, ...]
    links: tuple[DeclaredLink, ...]
    aliases: dict[str, str]
    include_roots: tuple[DeclaredIncludeRoot, ...] = ()
    #: Per internal target name, the module target whose private side it opens.
    internals: dict[str, str] = field(default_factory=dict)


@final
class CMakeTargetReader:
    """Reads plain CMake targets and the `<prefix>_add_<kind>(NAME ...)` wrappers of the Sushi stack."""

    def read(self, path: str, text: str) -> CMakeDeclarations:
        """Returns the declarations of the file at *path*, a repository-relative path."""
        targets: list[DeclaredTarget] = []
        links: list[DeclaredLink] = []
        aliases: dict[str, str] = {}
        roots: list[DeclaredIncludeRoot] = []
        internals: dict[str, str] = {}
        script = ScriptVariables()
        loops: list[tuple[str, list[str]]] = []
        in_tests = not K_TEST_FOLDERS.isdisjoint(posixpath.dirname(path).split("/"))
        for command in CMakeScript(text).commands():
            if command.name == "foreach":
                loops.append(self._loop(command, script.values))
                continue
            if command.name == "endforeach":
                if loops:
                    loops.pop()
                continue
            if command.name in K_BRANCHES:
                K_BRANCHES[command.name](script)
                continue
            arguments = list(self._expand(command.arguments, script.values))
            if not arguments:
                continue
            words = [argument.text for argument in arguments]
            if command.name == "set":
                values = words[1:]
                for stop in ("CACHE", "PARENT_SCOPE"):
                    if stop in values:
                        values = values[: values.index(stop)]
                script.assign(words[0], values)
            elif command.name == "list" and words[0] == "APPEND" and len(words) > 1:
                script.append(words[1], words[2:])
            elif command.name in ("add_library", "add_executable"):
                name = words[0]
                if "ALIAS" in words:
                    aliases[name] = words[-1]
                elif "IMPORTED" not in words and "$" not in name:
                    program = command.name == "add_executable"
                    kind = self._kind(in_tests, program)
                    where = Location(path, command.line)
                    interface = words[1:2] == ["INTERFACE"]
                    targets.append(DeclaredTarget(name, name, kind, where, interface))
            elif K_LINK_COMMAND.match(command.name):
                for owner in self._owners(words[0], loops):
                    links.extend(self._links(path, owner, arguments[1:], every_word=True))
            elif command.name == "target_include_directories":
                for owner in self._owners(words[0], loops):
                    for found in self._include_directories(path, owner, arguments[1:]):
                        (links if isinstance(found, DeclaredLink) else roots).append(found)
            elif opened := K_INTERNALS.match(command.name):
                module = f"{opened.group(1)}_{words[0]}"
                internals[f"{module}_internal"] = module
            elif K_WRAPPER.match(command.name):
                target = self._wrapped(path, command, words, in_tests)
                if target is not None:
                    targets.append(target)
                    if target.kind is not ModuleKind.TEST:
                        prefix = command.name.split("_add_", 1)[0]
                        aliases[f"{prefix}_{target.short_name}"] = target.name
                    links.extend(self._links(path, target.name, arguments, every_word=False))
        return CMakeDeclarations(tuple(targets), tuple(links), aliases, tuple(roots), internals)

    def _owners(self, written: str, loops: list[tuple[str, list[str]]]) -> list[str]:
        """Returns the targets a command's first argument stands for, one per value of a loop."""
        return dict(loops).get(written.strip("${}"), [written])

    def _include_directories(
        self, path: str, owner: str, arguments: list[Argument]
    ) -> Iterable[DeclaredLink | DeclaredIncludeRoot]:
        """Yields a link for each include root taken from a target, and each root handed on."""
        public = True
        for argument in arguments:
            word = argument.text
            if word in K_VISIBILITY:
                public = K_VISIBILITY[word]
            elif taken := K_TARGET_INCLUDE_ROOTS.match(word):
                yield DeclaredLink(owner, taken.group(1), public, Location(path, argument.line), True)
            elif public and not K_KEYWORD.match(word):
                directory = self._repository_directory(path, word)
                if directory is not None:
                    yield DeclaredIncludeRoot(owner, directory)

    def _repository_directory(self, path: str, written: str) -> str | None:
        """Returns *written* as a folder from the repository root, or None when only CMake knows it."""
        wrapped = K_BUILD_INTERFACE.match(written)
        spelled = wrapped.group(1) if wrapped else written
        base = posixpath.dirname(path)
        for variable in K_ROOT_VARIABLES + K_FOLDER_VARIABLES:
            if spelled.startswith(variable):
                spelled = spelled[len(variable):].lstrip("/")
                base = "" if variable in K_ROOT_VARIABLES else base
                break
        if "$" in spelled or posixpath.isabs(spelled):
            return None
        normal = posixpath.normpath(posixpath.join(base, spelled))
        return None if normal == "." or normal.startswith("..") else normal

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
        headers_only_list = False
        for argument in arguments:
            word = argument.text
            unwrapped = K_COMPILE_ONLY.match(word)
            if unwrapped:
                word = unwrapped.group(1)
            keyword = K_DEPENDENCY_KEYWORD.match(word)
            if keyword:
                reading = True
                headers_only_list = keyword.group(1) == "COMPILE_ONLY_"
                public = keyword.group(1) != "PRIVATE_" and keyword.group(2) not in ("LINK", "LINKS")
            elif word in K_VISIBILITY:
                public = K_VISIBILITY[word]
            elif K_KEYWORD.match(word):
                reading = every_word
            elif reading and word not in K_LINK_QUALIFIERS and not word.startswith(("-", "$")):
                if "${" not in word:
                    headers_only = headers_only_list or unwrapped is not None
                    yield DeclaredLink(owner, word, public, Location(path, argument.line), headers_only)
