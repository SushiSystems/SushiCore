# python_language.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads the Python files of a repository."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import final

from .model import Include, Module, ModuleKind
from .python_packages import PythonPackages


K_DOCSTRING = re.compile(r'^(?:#[^\n]*\n|\s)*"""(.+?)(?:"""|\n)')
K_HEAD_LENGTH = 6000


@final
class PythonLanguage:
    """Takes packages for modules where CMake builds nothing but tests, and no edge elsewhere."""

    def __init__(self, paths: Sequence[str], declared: Mapping[str, Module]) -> None:
        """Indexes the packages among *paths* unless *declared* holds a module that ships."""
        is_built = any(module.kind is not ModuleKind.TEST for module in declared.values())
        self._packages = PythonPackages(() if is_built else paths)

    def modules(self) -> dict[str, Module]:
        """Returns one module for each package."""
        return self._packages.modules()

    def reads(self, path: str) -> bool:
        """Returns whether *path* is a Python file."""
        return path.endswith(".py")

    def brief_of(self, text: str) -> str:
        """Returns the first line of the docstring that opens *text*."""
        found = K_DOCSTRING.search(text[:K_HEAD_LENGTH])
        return found.group(1).strip() if found else ""

    def includes_of(self, source: str, text: str) -> list[Include]:
        """Returns the imports of *source* that name a file of the repository."""
        return self._packages.imports_of(source, text)

    def packages_of(self, source: str, text: str) -> frozenset[str]:
        """Returns nothing: only a CMake link hands on an outside package."""
        return frozenset()
