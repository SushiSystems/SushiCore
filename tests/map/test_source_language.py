# test_source_language.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that a language from outside the package is read into the map."""

from __future__ import annotations

import pytest

from sushicore.map.map_builder import MapBuilder
from sushicore.map.model import Include, Location, Module, ModuleKind

from .sample_repository import MemoryRepositoryFiles


pytestmark = pytest.mark.small


class _NoteLanguage:
    """Takes each `.note` file for a module that uses the paths written in it."""

    def __init__(self, paths, declared) -> None:
        """Keeps the notes among *paths*."""
        self._notes = [path for path in paths if self.reads(path)]

    def modules(self) -> dict[str, Module]:
        """Returns the folder of each note as a module."""
        folders = [path.rsplit("/", 1)[0] for path in self._notes]
        return {one: Module(one, one, ModuleKind.LIBRARY, (one,), Location(one, 1)) for one in folders}

    def reads(self, path: str) -> bool:
        """Returns whether *path* is a note."""
        return path.endswith(".note")

    def brief_of(self, text: str) -> str:
        """Returns nothing: a note has no summary."""
        return ""

    def includes_of(self, source: str, text: str) -> list[Include]:
        """Returns one edge for each path in *text*."""
        return [Include(source, target, 1) for target in text.split()]

    def packages_of(self, source: str, text: str) -> frozenset[str]:
        """Returns nothing: a note uses no package."""
        return frozenset()


def test_a_language_brings_its_modules_and_its_edges():
    """Draws the modules and the dependency only the given language can read."""
    files = MemoryRepositoryFiles({"a/x.note": "b/y.note", "b/y.note": ""})
    repository = MapBuilder(files, "sample", (_NoteLanguage,)).build()
    assert sorted(repository.modules) == ["a", "b"]
    assert repository.includes == (Include("a/x.note", "b/y.note", 1),)
