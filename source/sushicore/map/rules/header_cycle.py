# header_cycle.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the files that include each other in a circle."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ..evidence import Evidence
from ..finding import Finding, RuleCard, Severity
from ..model import Location
from ..strong_groups import strong_groups


@final
class HeaderCycleRule:
    """Reports each group of files in which every member reaches every other through includes.

    An include below its file's own code closes no circle: whichever file comes first, that code is
    read before the other file needs it.
    """

    card = RuleCard(
        name="header-cycle",
        severity=Severity.VIOLATION,
        title="Files that include each other in a circle",
        why=(
            "Which of them compiles depends on the one included first, and an include guard hides"
            " it until the order changes."
        ),
        remedy=(
            "Forward-declare in one of them, or move the shared type into a header "
            "both include."
        ),
        is_gate=True,
    )

    def find(self, evidence: Evidence) -> Iterable[Finding]:
        """Yields one finding for each group whose first file belongs to a shipped module."""
        repository = evidence.repository
        graph: dict[str, list[str]] = {}
        early = [include for include in repository.includes if not include.late]
        for include in early:
            graph.setdefault(include.source, []).append(include.target)
        for group in strong_groups(graph):
            if len(group) < 2:
                continue
            files = sorted(group)
            owners = tuple(
                dict.fromkeys(repository.owners[f] for f in files if f in repository.owners)
            )
            if not owners or not evidence.analysis.ships(owners[0]):
                continue
            lines = tuple(
                Location(include.source, include.line)
                for include in early
                if include.source in files and include.target in files
            )
            yield Finding(self.card, owners, " <-> ".join(files), lines, len(files),
                          tuple(files))
