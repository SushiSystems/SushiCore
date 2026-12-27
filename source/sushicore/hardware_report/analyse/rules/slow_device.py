# slow_device.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the rows that were timed while the device ran below its best speed."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ..finding import Finding, Severity
from ..fleet import Fleet
from ..row_analysis import RowAnalysis

#: How many of the rows a finding names.
K_NAMED_ROWS = 3


@final
class SlowDeviceRule:
    """Reports the rows of a program that are left out because the device slowed down in them."""

    def find(self, fleet: Fleet) -> Iterable[Finding]:
        """Yields one finding for each program with such a row."""
        for device in fleet.devices:
            programs: dict[str, list[RowAnalysis]] = {}
            for row in device.slowed:
                programs.setdefault(row.program, []).append(row)
            for program, rows in programs.items():
                measured = len(rows) + sum(row.program == program for row in device.rows)
                names = ", ".join(f"{name.operation} {name.dtype} {name.size}"
                                  for name in (row.row.name for row in rows[:K_NAMED_ROWS]))
                more = f" and {len(rows) - K_NAMED_ROWS} more" if len(rows) > K_NAMED_ROWS else ""
                yield Finding(
                    Severity.NOTE, "slow device", device.label, program,
                    f"{len(rows)} of {measured} rows are left out, the device ran below its best "
                    f"speed: {names}{more}", weight=len(rows) / measured, program=program)
