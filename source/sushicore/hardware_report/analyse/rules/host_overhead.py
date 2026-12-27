# host_overhead.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the operations that wait for the host longer than for the device."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ..finding import Finding, Severity
from ..fleet import Fleet
from ..percentage import percentage

K_HOST_SHARE = 0.5


@final
class HostOverheadRule:
    """Reports an operation whose largest size still spends most of its wall time off the device."""

    def find(self, fleet: Fleet) -> Iterable[Finding]:
        """Yields one finding for each such kernel."""
        for device in fleet.devices:
            for kernel, rows in device.kernels().items():
                row = rows[-1]
                share = row.host_share or 0.0
                if share < K_HOST_SHARE:
                    continue
                yield Finding(
                    Severity.NOTE, "host overhead", device.label, str(kernel),
                    f"the device works {percentage(1.0 - share)} of the "
                    f"{row.wall_seconds * 1e3:.3g} ms at size {row.row.name.size}", weight=share, program=row.program)
