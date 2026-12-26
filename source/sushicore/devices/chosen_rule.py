# chosen_rule.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Gives the devices the levels a person chose for them."""

from __future__ import annotations

from collections.abc import Sequence
from typing import final

from .automatic_rule import AutomaticRule
from .device_choice import DeviceChoice
from .device_level import DeviceLevel
from .device_selection import DeviceSelection, SelectedDevice
from .machine_device import MachineDevice
from .selection_rule import SelectionRule, pick_main


@final
class ChosenRule:
    """Applies a choice, and another rule to the devices the choice does not name."""

    def __init__(self, choice: DeviceChoice, otherwise: SelectionRule | None = None) -> None:
        """Keep the choice and the rule for the rest, the automatic one when None."""
        self._choice = choice
        self._otherwise = otherwise or AutomaticRule()

    def select(self, devices: Sequence[MachineDevice]) -> DeviceSelection:
        """Return *devices*, in their order, with their levels.

        A main device that does not compute any more gives its role to the next one.
        """
        levels: list[tuple[MachineDevice, DeviceLevel, bool]] = []
        wanted: list[MachineDevice] = []
        for given in self._otherwise.select(devices).devices:
            chosen = self._choice.of(given.device)
            level = chosen.level if chosen is not None else None
            levels.append((given.device, level or given.level, level is not None))
            if chosen is not None and chosen.is_main:
                wanted.append(given.device)
        computing = [device for device, level, _ in levels if level.includes(DeviceLevel.USE)]
        main = next((device for device in computing if any(device is w for w in wanted)),
                    None) or pick_main(computing)
        return DeviceSelection(tuple(SelectedDevice(device, level, device is main, is_chosen)
                                     for device, level, is_chosen in levels), self._choice.targets)
