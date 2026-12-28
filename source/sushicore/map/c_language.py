# c_language.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads the C, C++ and shader files of a repository."""

from __future__ import annotations

import posixpath
import re
from collections.abc import Mapping, Sequence
from typing import final

from .include_resolver import IncludeResolver
from .model import K_CODE_SUFFIXES, Include, Module


K_BRIEF = re.compile(r"@brief[ \t]+(.+?)[ \t]*(?:\*/|$)", re.MULTILINE)
K_HEAD_LENGTH = 6000


@final
class CLanguage:
    """Takes its dependencies from `#include` lines and its modules from CMake alone."""

    def __init__(self, paths: Sequence[str], declared: Mapping[str, Module]) -> None:
        """Indexes the files among *paths* that an include may name."""
        self._resolver = IncludeResolver(path for path in paths if self.reads(path))

    def modules(self) -> dict[str, Module]:
        """Returns nothing: a C module is a CMake target."""
        return {}

    def reads(self, path: str) -> bool:
        """Returns whether the suffix of *path* is one of a source, a header or a shader."""
        return posixpath.splitext(path)[1] in K_CODE_SUFFIXES

    def brief_of(self, text: str) -> str:
        """Returns the first `@brief` near the top of *text*."""
        found = K_BRIEF.search(text[:K_HEAD_LENGTH])
        return found.group(1).strip() if found else ""

    def includes_of(self, source: str, text: str) -> list[Include]:
        """Returns the includes of *source* that name a file of the repository."""
        return self._resolver.includes_of(source, text)

    def packages_of(self, source: str, text: str) -> frozenset[str]:
        """Returns the first folder of each include no file of the repository answers."""
        return self._resolver.packages_of(source, text)
