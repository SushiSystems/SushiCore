# choice_editor.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Changes a choice as a person asks for it."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from typing import final

from .chosen_rule import ChosenRule
from .device_choice import ChosenDevice, DeviceChoice
from .device_level import DeviceLevel
from .device_name import DeviceName, unknown_device
from .errors import DevicesError
from .machine_device import MachineDevice
from .target_architecture import TargetArchitecture, target_named


@final
class ChoiceEditor:
    """Returns the choice after one change; the machine's devices say what a name means."""

    def __init__(self, devices: Sequence[MachineDevice]) -> None:
        """Keep the devices of the machine."""
        self._devices = tuple(devices)

    def absent(self, choice: DeviceChoice) -> tuple[ChosenDevice, ...]:
        """Return what was chosen for devices that are not in the machine now."""
        return tuple(chosen for chosen in choice.devices
                     if not any(device.is_same(chosen.device) for device in self._devices))

    def level_named(self, choice: DeviceChoice, word: str, level: DeviceLevel) -> DeviceChoice:
        """Give every device *word* fits the *level*.

        Raises:
            UnknownDeviceError: When the word fits nothing.
            DevicesError: When it is an architecture no device has and the level needs a device.
        """
        found, target = self._named(choice, word)
        if target is not None:
            if level is not DeviceLevel.BUILD:
                raise DevicesError(f"No device of this machine is a {target.name}, so it can only "
                                   f"be at '{DeviceLevel.BUILD.value}'.")
            return replace(choice, targets=(*self._other_targets(choice, target), target))
        for device in found:
            choice = self.level(choice, device, level)
        return choice

    def level(self, choice: DeviceChoice, device: MachineDevice,
              level: DeviceLevel) -> DeviceChoice:
        """Give *device* the *level*; a main device that stops computing loses that role."""
        before = choice.of(device)
        is_main = before is not None and before.is_main and level.includes(DeviceLevel.USE)
        return self._put(choice, ChosenDevice(device, level, is_main))

    def main_named(self, choice: DeviceChoice, word: str) -> DeviceChoice:
        """Make the one device *word* fits the main one.

        Raises:
            UnknownDeviceError: When the word fits no device of the machine.
            AmbiguousDeviceError: When it fits several.
        """
        return self.main(choice, DeviceName(word).one_of(self._devices))

    def main(self, choice: DeviceChoice, device: MachineDevice) -> DeviceChoice:
        """Make *device* the main one; it goes to `share` when its level lets it not compute."""
        choice = replace(choice, devices=tuple(
            replace(chosen, is_main=False) for chosen in choice.devices))
        before = choice.of(device)
        level = before.level if before is not None else None
        computes = any(device.is_same(other) for other in ChosenRule(choice).select(
            self._devices).at_least(DeviceLevel.USE))
        return self._put(choice, ChosenDevice(
            device, level if computes else DeviceLevel.SHARE, True))

    def forget_named(self, choice: DeviceChoice, word: str) -> DeviceChoice:
        """Forget what was chosen for every device and architecture *word* fits.

        Raises:
            UnknownDeviceError: When the word fits nothing.
        """
        found, target = self._named(choice, word)
        if target is not None:
            return replace(choice, targets=self._other_targets(choice, target))
        for device in found:
            choice = self.forget(choice, device)
        return choice

    def forget(self, choice: DeviceChoice, device: MachineDevice) -> DeviceChoice:
        """Forget what was chosen for *device*, so that the automatic rule holds for it."""
        return replace(choice, devices=tuple(
            chosen for chosen in choice.devices if not chosen.device.is_same(device)))

    def _named(self, choice: DeviceChoice,
               word: str) -> tuple[tuple[MachineDevice, ...], TargetArchitecture | None]:
        """Return the devices *word* fits, or the architecture it spells when no device has it."""
        known = (*self._devices, *(chosen.device for chosen in self.absent(choice)))
        found, target = DeviceName(word).among(known), target_named(word)
        if not found and target is None:
            raise unknown_device(word, known)
        return found, None if found else target

    @staticmethod
    def _other_targets(choice: DeviceChoice,
                       target: TargetArchitecture) -> tuple[TargetArchitecture, ...]:
        """Return the architectures of *choice* without *target*."""
        return tuple(other for other in choice.targets if other != target)

    @staticmethod
    def _put(choice: DeviceChoice, chosen: ChosenDevice) -> DeviceChoice:
        """Replace what *choice* holds for a device, drop what says nothing, and add what is new."""
        replaced = tuple(chosen if old.device.is_same(chosen.device) else old
                         for old in choice.devices)
        if chosen not in replaced:
            replaced = (*replaced, chosen)
        return replace(choice, devices=tuple(
            entry for entry in replaced if entry.level is not None or entry.is_main))
