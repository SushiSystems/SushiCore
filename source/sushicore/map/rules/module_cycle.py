# module_cycle.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the modules that include each other in a circle."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ..evidence import Evidence
from ..finding import Finding, RuleCard, Severity


@final
class ModuleCycleRule:
    """Reports each group of modules in which every member reaches every other."""

    card = RuleCard(
        name="module-cycle",
        severity=Severity.VIOLATION,
        title="Modules that include each other in a circle",
        why="None of them can be built, tested, replaced or understood without all the others.",
        remedy=(
            "Move what both sides need into a lower module, or let the lower one own an interface"
            " the upper one implements."
        ),
        is_gate=True,
    )

    def find(self, evidence: Evidence) -> Iterable[Finding]:
        """Yields one finding for each group, the largest first."""
        for group in evidence.analysis.cycles():
            inside = set(group)
            lines = tuple(
                relation.first_include
                for relation in evidence.analysis.shipped_relations()
                if relation.first_include and {relation.source, relation.target} <= inside
            )
            names = " <-> ".join(evidence.name(module) for module in group)
            yield Finding(self.card, group, names, lines, len(group))
