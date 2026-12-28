# hub_module.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the modules that many use and that use many."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ..evidence import Evidence
from ..finding import Finding, RuleCard, Severity

K_LEAST = 5


@final
class HubModuleRule:
    """Reports each module in the top tenth both by its users and by what it depends on."""

    card = RuleCard(
        name="hub-module",
        severity=Severity.ADVICE,
        title="A module between everything and everything",
        why=(
            "A change anywhere below it reaches everything above it, so it carries changes across"
            " the repository."
        ),
        remedy="Split it along the groups of users it has; each half then needs less.",
    )

    def find(self, evidence: Evidence) -> Iterable[Finding]:
        """Yields one finding for each hub, the busiest first."""
        users, needs = evidence.users, evidence.needs
        for module in sorted(evidence.highest(users, K_LEAST) & evidence.highest(needs, K_LEAST)):
            message = (
                f"{evidence.name(module)}: {users[module]} modules use it,"
                f" it uses {needs[module]}"
            )
            yield Finding(self.card, (module,), message, weight=users[module] * needs[module])
