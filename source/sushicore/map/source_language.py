# source_language.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Defines what the map asks of one programming language."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Protocol

from .model import Include, Module


class SourceLanguage(Protocol):
    """Reads the files of one language in one repository."""

    def modules(self) -> dict[str, Module]:
        """Returns the modules the language itself declares, by folder."""
        ...

    def reads(self, path: str) -> bool:
        """Returns whether the file at *path* is written in this language."""
        ...

    def brief_of(self, text: str) -> str:
        """Returns the one line a file says about itself, or an empty string."""
        ...

    def includes_of(self, source: str, text: str) -> list[Include]:
        """Returns the files of the repository that *text*, the content of *source*, uses."""
        ...

    def packages_of(self, source: str, text: str) -> frozenset[str]:
        """Returns the outside packages that *text*, the content of *source*, uses."""
        ...


#: Prepares a language for a repository, from its paths and the modules its build files declare.
LanguageMaker = Callable[[Sequence[str], Mapping[str, Module]], SourceLanguage]
