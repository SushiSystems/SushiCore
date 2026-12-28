# hidden_coupling.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the modules that change together without a dependency."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from itertools import combinations
from typing import final

from ..evidence import Evidence
from ..finding import Finding, RuleCard, Severity

K_LEAST_COMMITS = 8
K_LEAST_SHARE = 0.4
#: A commit that touches more modules than this is a sweep and says nothing about a pair.
K_WIDEST_COMMIT = 10


@final
class HiddenCouplingRule:
    """Reads the git history for pairs of modules that are committed together."""

    card = RuleCard(
        name="hidden-coupling",
        severity=Severity.ADVICE,
        title="Changed together, with no dependency between them",
        why=(
            "They share a decision the code does not show, so whoever changes one has to remember"
            " the other."
        ),
        remedy=(
            "Name the shared decision: give it one owner both depend on, or write a test that "
            "fails when they part."
        ),
    )

    def find(self, evidence: Evidence) -> Iterable[Finding]:
        """Yields one finding for each pair, the most often changed together first."""
        joined: Counter[tuple[str, str]] = Counter()
        for modules in evidence.changed_together:
            if len(modules) <= K_WIDEST_COMMIT:
                joined.update(combinations(sorted(modules), 2))
        tied = {frozenset((r.source, r.target)) for r in evidence.analysis.shipped_relations()}
        for (first, second), count in joined.items():
            share = count / min(evidence.changes[first], evidence.changes[second])
            is_rare = count < K_LEAST_COMMITS or share < K_LEAST_SHARE
            if is_rare or frozenset((first, second)) in tied:
                continue
            message = (
                f"{evidence.name(first)} and {evidence.name(second)}: "
                f"{count} commits changed both, {share:.0%} of the quieter one's"
            )
            yield Finding(self.card, (first, second), message, weight=count)
