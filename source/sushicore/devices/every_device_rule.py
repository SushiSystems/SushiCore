# every_device_rule.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Turns every device of a machine on."""

from __future__ import annotations

from collections.abc import Sequence
from typing import final

from .device_level import DeviceLevel
from .device_selection import DeviceSelection, SelectedDevice
from .machine_device import MachineDevice
from .selection_rule import pick_main


@final
class EveryDeviceRule:
    """Leaves no device out, for a run that measures the machine."""

    def select(self, devices: Sequence[MachineDevice]) -> DeviceSelection:
        """Return *devices*, in their order, every one of them on."""
        main = pick_main(devices)
        return DeviceSelection(tuple(SelectedDevice(device, DeviceLevel.SHARE, device is main)
                                     for device in devices))
