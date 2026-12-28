# unused_dependency.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the declared dependencies nothing includes."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ..evidence import Evidence
from ..finding import Finding, RuleCard, Severity


@final
class UnusedDependencyRule:
    """Reports each CMake dependency whose headers no file of the module includes."""

    card = RuleCard(
        name="unused-dependency",
        severity=Severity.VIOLATION,
        title="Declared in CMake, but nothing includes it",
        why=(
            "It orders the build, relinks the module and tells a reader about a dependency that "
            "is not there."
        ),
        remedy="Delete the name from the CMake line.",
    )

    def find(self, evidence: Evidence) -> Iterable[Finding]:
        """Yields one finding for each unused line."""
        for relation in evidence.analysis.unused():
            where = (relation.link.where,) if relation.link else ()
            message = f"{evidence.name(relation.source)} -> {evidence.name(relation.target)}"
            yield Finding(self.card, (relation.source, relation.target), message, where)
