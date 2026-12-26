# device_source_memory.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Provides a device source that lists the devices it was given."""

from __future__ import annotations

from typing import final

from .machine_device import MachineDevice


@final
class InMemoryDeviceSource:
    """Lists fixed devices and counts how often it was asked."""

    def __init__(self, *devices: MachineDevice) -> None:
        """Keep the devices."""
        self._devices = devices
        self.asked = 0

    def devices(self) -> tuple[MachineDevice, ...]:
        """Return the devices."""
        self.asked += 1
        return self._devices
