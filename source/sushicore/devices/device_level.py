# device_level.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Defines the levels a person gives a device."""

from __future__ import annotations

from enum import Enum
from typing import final


@final
class DeviceLevel(Enum):
    """How far a device takes part; the value is its word in files and commands."""

    OFF = "off"
    BUILD = "build"
    USE = "use"
    SHARE = "share"

    def includes(self, other: DeviceLevel) -> bool:
        """Return whether a device at this level does everything one at *other* does."""
        order = tuple(DeviceLevel)
        return order.index(self) >= order.index(other)
