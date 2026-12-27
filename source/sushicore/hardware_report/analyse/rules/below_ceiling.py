# below_ceiling.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the kernels far from what their device can do."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ..finding import Finding, Severity
from ..fleet import Fleet
from ..percentage import percentage
from ..row_analysis import Limit

#: A kernel below this share of its ceiling has room worth a look.
K_LOW_SHARE = 0.4


@final
class BelowCeilingRule:
    """Reports, for each kernel, the size at which it is furthest from its ceiling.

    A row that starting the kernels holds back is left to `ManyLaunchesRule`.
    """

    def find(self, fleet: Fleet) -> Iterable[Finding]:
        """Yields one finding for each kernel below K_LOW_SHARE at some size."""
        for device in fleet.devices:
            for kernel, rows in device.kernels().items():
                judged = [row for row in rows
                          if row.share is not None and row.limit is not Limit.LAUNCH]
                if not judged:
                    continue
                worst = min(judged, key=lambda row: row.share or 0.0)
                share = worst.share or 0.0
                if share >= K_LOW_SHARE:
                    continue
                variant = f", variant {', '.join(worst.row.variants)}" if worst.row.variants else ""
                yield Finding(
                    Severity.SLOW, "below ceiling", device.label, str(kernel),
                    f"{percentage(share)} of its {worst.limit.value} ceiling at size "
                    f"{worst.row.name.size}{variant}", weight=1.0 - share, program=worst.program)
