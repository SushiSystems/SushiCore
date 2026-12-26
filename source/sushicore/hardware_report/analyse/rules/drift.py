# drift.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the devices that slowed down while the suite ran."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ..finding import Finding, Severity
from ..fleet import Fleet

#: A device that keeps less than this part of a rate has slowed: heat, power or another program.
K_KEPT = 0.9


@final
class DriftRule:
    """Compares the rates measured before the suite with the same rates measured after it."""

    def find(self, fleet: Fleet) -> Iterable[Finding]:
        """Yields one finding for each rate a device lost."""
        for device in fleet.devices:
            before = {(c.name, c.dtype, c.size): c for c in device.measured.before}
            for late in device.measured.after:
                early = before.get((late.name, late.dtype, late.size))
                if early is None or early.value <= 0 or not early.unit.endswith("/s"):
                    continue
                kept = late.value / early.value
                if kept >= K_KEPT:
                    continue
                subject = " ".join(filter(None, (late.name, late.dtype)))
                yield Finding(Severity.NOTE, "drift", device.label, subject,
                              f"{kept:.0%} of its first rate was left at the end of the suite",
                              weight=1.0 - kept)
