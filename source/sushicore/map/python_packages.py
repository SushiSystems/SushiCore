# python_packages.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads the packages of a Python repository and which file imports which."""

from __future__ import annotations

import posixpath
import re
from collections.abc import Iterable, Iterator
from typing import final

from .model import Include, Location, Module, ModuleKind


K_PACKAGE_FILE = "__init__.py"
K_PROGRAM_FILE = "__main__.py"
K_TEST_FOLDERS = frozenset({"test", "tests"})
#: An import written at the start of a line; one inside a function or a type check is left out.
K_IMPORT = re.compile(
    r"^(?:from[ \t]+(?P<base>\.*[\w.]*)[ \t]+import[ \t]+(?P<names>\([^)]*\)|[^\n#]+)"
    r"|import[ \t]+(?P<plain>[^\n#]+))",
    re.MULTILINE,
)
K_COMMENT = re.compile(r"#[^\n]*")


@final
class PythonPackages:
    """Finds the packages among the files of a repository and resolves the imports between them."""

    def __init__(self, paths: Iterable[str]) -> None:
        """Indexes the Python files among *paths*."""
        self._files = frozenset(path for path in paths if path.endswith(".py"))
        self._folders = {
            posixpath.dirname(p) for p in self._files if posixpath.basename(p) == K_PACKAGE_FILE
        }
        self._roots = {""} | {posixpath.dirname(folder) for folder in self._folders} - self._folders

    def modules(self) -> dict[str, Module]:
        """Returns one module for each folder that is a package, by the folder."""
        found: dict[str, Module] = {}
        for folder in sorted(self._folders - {""}):
            is_test = not K_TEST_FOLDERS.isdisjoint(folder.split("/"))
            found[folder] = Module(
                directory=folder,
                name=folder.rsplit("/", 1)[-1],
                kind=ModuleKind.TEST if is_test else ModuleKind.LIBRARY,
                targets=(),
                declared_at=Location(f"{folder}/{K_PACKAGE_FILE}", 1),
                has_program=f"{folder}/{K_PROGRAM_FILE}" in self._files,
            )
        return found

    def imports_of(self, source: str, text: str) -> list[Include]:
        """Returns the files of the repository that *text*, the content of *source*, imports."""
        found: dict[str, Include] = {}
        for match in K_IMPORT.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            for target in self._targets(source, match):
                if target != source:
                    found.setdefault(target, Include(source, target, line))
        return list(found.values())

    def _targets(self, source: str, match: re.Match[str]) -> Iterator[str]:
        """Yields the file each name of one import statement stands for."""
        if match["plain"] is not None:
            for name in self._names(match["plain"]):
                yield from self._first(self._bases(source, name))
            return
        for name in self._names(match["names"]):
            bases = self._bases(source, match["base"])
            inner = [posixpath.join(base, name) for base in bases]
            yield from self._first([*inner, *bases])

    def _names(self, listed: str) -> list[str]:
        """Returns the names of an import list, without what each is renamed to."""
        parts = K_COMMENT.sub("", listed).strip("()\n ").split(",")
        return [part.split()[0] for part in parts if part.split()]

    def _bases(self, source: str, dotted: str) -> list[str]:
        """Returns the paths, without a suffix, that a dotted name may stand for in *source*."""
        name = dotted.lstrip(".")
        dots = len(dotted) - len(name)
        relative = name.replace(".", "/")
        if not dots:
            return [posixpath.join(root, relative) for root in sorted(self._roots)]
        folder = posixpath.dirname(source)
        for _ in range(dots - 1):
            folder = posixpath.dirname(folder)
        return [posixpath.join(folder, relative).rstrip("/")]

    def _first(self, candidates: Iterable[str]) -> Iterator[str]:
        """Yields the first of *candidates* that is a file or a package of the repository."""
        for candidate in candidates:
            for path in (f"{candidate}.py", f"{candidate}/{K_PACKAGE_FILE}"):
                if path in self._files:
                    yield path
                    return
