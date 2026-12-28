# cheap_cut.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the single includes that tie a module to many others."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ..evidence import Evidence
from ..finding import Finding, RuleCard, Severity

#: A cut that frees fewer modules than this is not worth a line.
K_LEAST_FREED = 5
K_MOST_CUTS = 15


@final
class CheapCutRule:
    """Reports each dependency held by one include whose removal would unhook a whole branch."""

    card = RuleCard(
        name="cheap-cut",
        severity=Severity.ADVICE,
        title="One include that pulls in many modules",
        why=(
            "The module is rebuilt with all of them and cannot leave without them, for the sake "
            "of one line."
        ),
        remedy=(
            "Look at the one line: a forward declaration, a smaller header or a parameter often "
            "replaces it."
        ),
    )

    def find(self, evidence: Evidence) -> Iterable[Finding]:
        """Yields the heaviest cuts, those that free the most modules first."""
        graph: dict[str, set[str]] = {}
        single = []
        for relation in evidence.analysis.shipped_relations():
            graph.setdefault(relation.source, set()).add(relation.target)
            if relation.includes == 1:
                single.append(relation)
        found = []
        for relation in single:
            if not relation.first_include:
                continue
            freed = self._reach(graph, relation.source) - self._reach(
                graph, relation.source, relation.target
            )
            if len(freed) >= K_LEAST_FREED:
                found.append((len(freed), relation))
        for freed_count, relation in sorted(found, key=lambda one: -one[0])[:K_MOST_CUTS]:
            message = (f"{evidence.name(relation.source)} -> {evidence.name(relation.target)}: "
                       f"without it {freed_count} modules fall away")
            yield Finding(self.card, (relation.source, relation.target), message,
                          (relation.first_include,), freed_count)

    def _reach(self, graph: dict[str, set[str]], start: str, without: str = "") -> set[str]:
        """Returns every module *start* reaches, not stepping from it straight to *without*."""
        seen: set[str] = set()
        waiting = [target for target in graph.get(start, ()) if target != without]
        while waiting:
            here = waiting.pop()
            if here not in seen:
                seen.add(here)
                waiting.extend(graph.get(here, ()))
        return seen
