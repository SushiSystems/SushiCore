# selection_rule.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Defines what gives the devices of a machine their levels."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from .device_kind import DeviceKind
from .device_selection import DeviceSelection
from .machine_device import MachineDevice


class SelectionRule(Protocol):
    """Gives each device of a machine a level, and one of them the role of the main device."""

    def select(self, devices: Sequence[MachineDevice]) -> DeviceSelection:
        """Return *devices*, in their order, with their levels."""
        ...


def pick_main(devices: Sequence[MachineDevice]) -> MachineDevice | None:
    """Return the device work goes to when nobody says where, or None without a device.

    A card comes before a GPU inside a processor, and that before the processor. Among equals the
    one with the most memory comes first, then the order of their ids, which no restart changes.
    """
    order = tuple(DeviceKind)
    return min(devices, default=None, key=lambda device: (
        order.index(device.kind), -device.memory_bytes, device.uuid, device.pci, device.name))
