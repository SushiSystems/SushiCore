# undeclared_dependency.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the includes no CMake line accounts for."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ..evidence import Evidence
from ..finding import Finding, RuleCard, Severity


@final
class UndeclaredDependencyRule:
    """Reports each module that includes another one its CMake file never names.

    A module with no readable link at all is left out: a CMake function links it.
    """

    card = RuleCard(
        name="undeclared-dependency",
        severity=Severity.VIOLATION,
        title="Included, but no CMake line declares it",
        why="It builds only while some other target happens to hand the include folder on.",
        remedy="Add the module to the target's dependency list, or remove the include.",
    )

    def find(self, evidence: Evidence) -> Iterable[Finding]:
        """Yields one finding for each pair of modules, the most included first."""
        readable = {link.source for link in evidence.repository.links}
        for relation in evidence.analysis.undeclared():
            if relation.source not in readable:
                continue
            where = (relation.first_include,) if relation.first_include else ()
            message = f"{evidence.name(relation.source)} -> {evidence.name(relation.target)}"
            yield Finding(
                self.card, (relation.source, relation.target), message, where, relation.includes
            )
