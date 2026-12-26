# battery_power.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the reports made on a battery."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ..finding import Finding, Severity
from ..fleet import Fleet


@final
class BatteryPowerRule:
    """Reports a machine that ran on its battery, where a laptop holds its clocks down."""

    def find(self, fleet: Fleet) -> Iterable[Finding]:
        """Yields one finding for each device of such a machine."""
        for device in fleet.devices:
            if device.report.machine.on_battery:
                yield Finding(Severity.NOTE, "battery power", device.label, "whole device",
                              "the machine ran on its battery, so its rates are below its best")
