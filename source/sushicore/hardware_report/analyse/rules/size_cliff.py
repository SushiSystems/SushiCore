# size_cliff.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the kernels that lose their speed when the size grows."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ..finding import Finding, Severity
from ..fleet import Fleet

#: A kernel falls off a cliff when its rate drops below this part of its rate at a smaller size.
K_CLIFF = 0.6


@final
class SizeCliffRule:
    """Reports the size where a kernel's rate falls, which points at a cache or a blocking choice."""

    def find(self, fleet: Fleet) -> Iterable[Finding]:
        """Yields the deepest fall of each kernel that has one."""
        for device in fleet.devices:
            for kernel, rows in device.kernels().items():
                worst = None
                best = rows[0]
                for row in rows[1:]:
                    kept = row.rate / best.rate if best.rate > 0 else 1.0
                    if kept < K_CLIFF and (worst is None or kept < worst[0]):
                        worst = (kept, best, row)
                    best = max(best, row, key=lambda candidate: candidate.rate)
                if worst is None:
                    continue
                kept, high, low = worst
                yield Finding(
                    Severity.SLOW, "size cliff", device.label, str(kernel),
                    f"{high.rate:.4g} {high.row.rate_unit} at size {high.row.name.size}, "
                    f"{low.rate:.4g} at size {low.row.name.size}",
                    weight=1.0 - kept, program=low.program)
