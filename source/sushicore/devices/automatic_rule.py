# automatic_rule.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Gives the devices their levels where nobody chose."""

from __future__ import annotations

from collections.abc import Sequence
from typing import final

from .device_kind import DeviceKind
from .device_level import DeviceLevel
from .device_selection import DeviceSelection, SelectedDevice
from .machine_device import MachineDevice
from .selection_rule import pick_main


@final
class AutomaticRule:
    """Turns every device on, except a GPU inside a processor that has a card beside it."""

    def select(self, devices: Sequence[MachineDevice]) -> DeviceSelection:
        """Return *devices*, in their order, with their levels."""
        has_card = any(device.kind is DeviceKind.CARD for device in devices)
        spare = {id(device) for device in devices
                 if has_card and device.kind is DeviceKind.INTEGRATED}
        main = pick_main([device for device in devices if id(device) not in spare])
        return DeviceSelection(tuple(
            SelectedDevice(device, DeviceLevel.OFF if id(device) in spare else DeviceLevel.SHARE,
                           device is main) for device in devices))
