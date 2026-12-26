# named_rule.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Gives the devices the levels one run asks for by name."""

from __future__ import annotations

from collections.abc import Sequence
from typing import final

from .device_level import DeviceLevel
from .device_name import DeviceName, unknown_device
from .device_selection import DeviceSelection, SelectedDevice
from .machine_device import MachineDevice
from .selection_rule import pick_main
from .target_architecture import TargetArchitecture, target_named


@final
class NamedRule:
    """Turns on the devices a list names, the first as the main one, and every other off."""

    def __init__(self, words: Sequence[str]) -> None:
        """Keep the *words*, each as :class:`~.device_name.DeviceName` takes it."""
        self._words = tuple(words)

    def select(self, devices: Sequence[MachineDevice]) -> DeviceSelection:
        """Return *devices*, in their order, with their levels.

        Raises:
            UnknownDeviceError: When a word names no device and no architecture.
        """
        named: list[MachineDevice] = []
        targets: list[TargetArchitecture] = []
        main: MachineDevice | None = None
        for word in self._words:
            found = DeviceName(word).among(devices)
            target = target_named(word)
            if not found and target is None:
                raise unknown_device(word, devices)
            if not found and target is not None:
                targets.append(target)
            main = main or pick_main(found)
            named.extend(found)
        return DeviceSelection(tuple(
            SelectedDevice(device, DeviceLevel.SHARE if any(device is n for n in named)
                           else DeviceLevel.OFF, device is main, True) for device in devices),
            tuple(targets))
