# device_choice.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Holds what a person chose for the devices of a machine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from .device_level import DeviceLevel
from .machine_device import MachineDevice
from .target_architecture import TargetArchitecture


@final
@dataclass(frozen=True, slots=True)
class ChosenDevice:
    """What a person chose for one device.

    Args:
        level: The level, or None when the person chose the main device and no level.
        is_main: Whether work that names no device goes here.
    """

    device: MachineDevice
    level: DeviceLevel | None = None
    is_main: bool = False


@final
@dataclass(frozen=True, slots=True)
class DeviceChoice:
    """Every choice of one person on one machine; a device without one is not in it.

    Args:
        targets: The architectures to compile for beside those of the devices.
    """

    devices: tuple[ChosenDevice, ...] = ()
    targets: tuple[TargetArchitecture, ...] = ()

    def of(self, device: MachineDevice) -> ChosenDevice | None:
        """Return what was chosen for *device*, or None when nothing was."""
        return next((chosen for chosen in self.devices if chosen.device.is_same(device)), None)
