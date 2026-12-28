# upward_dependency.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the dependencies that go against the declared tier order."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ..evidence import Evidence
from ..finding import Finding, RuleCard, Severity


@final
class UpwardDependencyRule:
    """Compares each dependency with the tiers `tools/settings.py` lists."""

    card = RuleCard(
        name="upward-dependency",
        severity=Severity.VIOLATION,
        title="A lower tier depends on a higher one",
        why=(
            "The lower module can no longer be used or tested without the tier that is built on "
            "it."
        ),
        remedy=(
            "Invert it: let the lower module declare an interface that the higher one implements,"
            " or move the code down."
        ),
    )

    def find(self, evidence: Evidence) -> Iterable[Finding]:
        """Yields one finding for each pair of modules, the most included first."""
        tiers = evidence.repository.tiers
        for relation in evidence.analysis.shipped_relations():
            if not tiers.is_upward(relation.source, relation.target):
                continue
            line = relation.first_include or (relation.link.where if relation.link else None)
            message = (f"{evidence.name(relation.source)} ({tiers.tier_of(relation.source)}) -> "
                       f"{evidence.name(relation.target)} ({tiers.tier_of(relation.target)})")
            yield Finding(self.card, (relation.source, relation.target), message,
                          (line,) if line else (), relation.includes)
