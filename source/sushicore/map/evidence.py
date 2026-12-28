# evidence.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Holds everything a rule may read: the map, its analysis and the change history."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from functools import cached_property
from typing import final

from .dependency_analysis import DependencyAnalysis
from .model import ModuleKind


@final
class Evidence:
    """Gives the rules one repository, and what several of them would otherwise each count."""

    def __init__(
        self, analysis: DependencyAnalysis, commits: Iterable[frozenset[str]] = ()
    ) -> None:
        """Keeps the analysis of a repository and the files each of its commits changed."""
        self.repository = analysis.repository
        self.analysis = analysis
        self._commits = tuple(commits)

    @cached_property
    def changed_together(self) -> tuple[frozenset[str], ...]:
        """Returns the shipped modules each commit changed, for the commits that changed one."""
        owners = self.repository.owners
        shipped = set(self.analysis.shipped())
        found = (
            frozenset(owners[path] for path in paths if owners.get(path) in shipped)
            for paths in self._commits
        )
        return tuple(modules for modules in found if modules)

    @cached_property
    def changes(self) -> Counter[str]:
        """Returns how many commits changed each shipped module."""
        return Counter(module for modules in self.changed_together for module in modules)

    @cached_property
    def users(self) -> Counter[str]:
        """Returns how many shipped modules depend on each module."""
        return Counter(relation.target for relation in self.analysis.shipped_relations())

    @cached_property
    def needs(self) -> Counter[str]:
        """Returns how many shipped modules each module depends on."""
        return Counter(relation.source for relation in self.analysis.shipped_relations())

    def name(self, directory: str) -> str:
        """Returns the name of the module at *directory*."""
        return self.repository.modules[directory].name

    def is_test_file(self, path: str) -> bool:
        """Returns whether *path* belongs to a test module or lies in a folder of tests."""
        owner = self.repository.owners.get(path)
        if owner and self.repository.modules[owner].kind is ModuleKind.TEST:
            return True
        return any(part in ("test", "tests") for part in path.split("/")[:-1])

    def is_own_test(self, path: str, directory: str) -> bool:
        """Returns whether a test at *path* mirrors the module at *directory*, by the folder."""
        return directory.rsplit("/", 1)[-1] in path.split("/")

    def highest(self, counts: Counter[str], least: int) -> set[str]:
        """Returns the shipped modules in the top tenth of *counts* that also reach *least*."""
        values = sorted(counts[module] for module in self.analysis.shipped())
        if not values:
            return set()
        bar = max(least, values[int(len(values) * 0.9)])
        return {module for module in self.analysis.shipped() if counts[module] >= bar}
