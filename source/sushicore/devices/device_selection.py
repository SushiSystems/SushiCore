# device_selection.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Holds the devices of a machine with the level each one has."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace
from typing import final

from .device_level import DeviceLevel
from .machine_device import MachineDevice
from .target_architecture import TargetArchitecture


@final
@dataclass(frozen=True, slots=True)
class SelectedDevice:
    """One device with its level.

    Args:
        is_main: Whether work that names no device goes here.
        is_chosen: Whether a person gave the level, and no rule.
    """

    device: MachineDevice
    level: DeviceLevel
    is_main: bool = False
    is_chosen: bool = False


@final
@dataclass(frozen=True, slots=True)
class DeviceSelection:
    """What setup, a build and a run ask for the devices they serve.

    Args:
        targets: The architectures to compile for beside those of the devices.
    """

    devices: tuple[SelectedDevice, ...]
    targets: tuple[TargetArchitecture, ...] = ()

    def also_for(self, targets: Iterable[TargetArchitecture]) -> DeviceSelection:
        """Return this selection with *targets* to compile for as well."""
        return replace(self, targets=tuple(dict.fromkeys((*self.targets, *targets))))

    def main(self) -> MachineDevice | None:
        """Return the main device, or None when no device computes."""
        return next((selected.device for selected in self.devices if selected.is_main), None)

    def at_least(self, level: DeviceLevel) -> tuple[MachineDevice, ...]:
        """Return the devices at *level* or above it."""
        return tuple(s.device for s in self.devices if s.level.includes(level))

    def makers(self) -> tuple[str, ...]:
        """Return each maker with a GPU or an architecture to compile for, sorted."""
        return tuple(sorted({device.maker for device in self.at_least(DeviceLevel.BUILD)
                             if device.kind.is_gpu} | {target.maker for target in self.targets}))

    def architectures(self, maker: str) -> tuple[str, ...]:
        """Return each architecture of *maker* to compile for, sorted."""
        named = {device.architecture for device in self.at_least(DeviceLevel.BUILD)
                 if device.maker == maker}
        named.update(target.name for target in self.targets if target.maker == maker)
        return tuple(sorted(named - {""}))
