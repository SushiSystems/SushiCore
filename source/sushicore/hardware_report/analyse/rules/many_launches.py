# many_launches.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the operations whose time goes into starting kernels."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ..finding import Finding, Severity
from ..fleet import Fleet

K_LAUNCH_SHARE = 0.5
#: An operation of fewer kernels than this has nothing to merge.
K_FEWEST_LAUNCHES = 3


@final
class ManyLaunchesRule:
    """Reports an operation that several launches hold back even at its largest size."""

    def find(self, fleet: Fleet) -> Iterable[Finding]:
        """Yields one finding for each such kernel."""
        for device in fleet.devices:
            for kernel, rows in device.kernels().items():
                row = rows[-1]
                share = row.launch_share or 0.0
                if share < K_LAUNCH_SHARE or row.row.dispatches < K_FEWEST_LAUNCHES:
                    continue
                yield Finding(
                    Severity.SLOW, "many launches", device.label, str(kernel),
                    f"{row.row.dispatches:g} launches take {share:.0%} of the time at size "
                    f"{row.row.name.size}", weight=share, program=row.program)
