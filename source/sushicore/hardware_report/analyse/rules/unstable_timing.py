# unstable_timing.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the programs whose samples disagree with each other."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ..finding import Finding, Severity
from ..fleet import Fleet
from ..row_analysis import RowAnalysis

#: The quartiles of a steady row are closer to each other than this part of its median.
K_STEADY_SPREAD = 0.15


@final
class UnstableTimingRule:
    """Reports how many rows of a program are too noisy to compare."""

    def find(self, fleet: Fleet) -> Iterable[Finding]:
        """Yields one finding for each program with a noisy row."""
        for device in fleet.devices:
            programs: dict[str, list[RowAnalysis]] = {}
            for row in device.rows:
                programs.setdefault(row.program, []).append(row)
            for program, rows in programs.items():
                noisy = [row for row in rows if row.spread > K_STEADY_SPREAD]
                if not noisy:
                    continue
                worst = max(noisy, key=lambda row: row.spread)
                name = worst.row.name
                yield Finding(
                    Severity.NOTE, "unstable timing", device.label, program,
                    f"{len(noisy)} of {len(rows)} rows spread by more than {K_STEADY_SPREAD:.0%}; "
                    f"{name.operation} {name.dtype} {name.size} by {worst.spread:.0%}",
                    weight=len(noisy) / len(rows), program=program)
