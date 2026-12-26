# above_ceiling.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the rows that are faster than the device was measured to allow."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ..finding import Finding, Severity
from ..fleet import Fleet

#: Noise lifts a row a little above its ceiling; past this the ceiling or the cost is wrong.
K_ABOVE = 1.25


@final
class AboveCeilingRule:
    """Reports a kernel whose share cannot be trusted."""

    def find(self, fleet: Fleet) -> Iterable[Finding]:
        """Yields the highest row of each such kernel."""
        for device in fleet.devices:
            for kernel, rows in device.kernels().items():
                row = max(rows, key=lambda candidate: candidate.share or 0.0)
                if (row.share or 0.0) <= K_ABOVE:
                    continue
                yield Finding(
                    Severity.NOTE, "above ceiling", device.label, str(kernel),
                    f"{row.share:.0%} of the {row.limit.value} ceiling at size {row.row.name.size}: "
                    "the measured ceiling or the stated cost is wrong",
                    weight=row.share or 0.0, program=row.program)
