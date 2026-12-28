# busy_base.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the modules many depend on that keep changing."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ..evidence import Evidence
from ..finding import Finding, RuleCard, Severity

K_LEAST_USERS = 8
K_LEAST_CHANGES = 10


@final
class BusyBaseRule:
    """Compares how often each module is committed with how many modules use it."""

    card = RuleCard(
        name="busy-base",
        severity=Severity.ADVICE,
        title="Many modules rest on it and it keeps changing",
        why="Every change rebuilds and may break all of its users.",
        remedy=(
            "Separate the part that changes from the part the others include, and let them "
            "include only the second."
        ),
    )

    def find(self, evidence: Evidence) -> Iterable[Finding]:
        """Yields one finding for each such module, the most costly first."""
        users, changes = evidence.users, evidence.changes
        for module in sorted(
            evidence.highest(users, K_LEAST_USERS) & evidence.highest(changes, K_LEAST_CHANGES)
        ):
            message = (
                f"{evidence.name(module)}: {users[module]} modules use it,"
                f" {changes[module]} recent commits changed it"
            )
            yield Finding(self.card, (module,), message, weight=users[module] * changes[module])
