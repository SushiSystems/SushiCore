# device_board.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Holds the state of a picker that shows one device to a row."""

from __future__ import annotations

from collections.abc import Sequence
from typing import final

from .choice_editor import ChoiceEditor
from .chosen_rule import ChosenRule
from .device_choice import DeviceChoice
from .device_level import DeviceLevel
from .device_selection import DeviceSelection
from .machine_device import MachineDevice


@final
class DeviceBoard:
    """One row of a machine's devices in focus, and the choice as it is after each step."""

    def __init__(self, devices: Sequence[MachineDevice], choice: DeviceChoice) -> None:
        """Start on the first of *devices*, of which there is at least one."""
        self._devices = tuple(devices)
        self._editor = ChoiceEditor(self._devices)
        self.choice = choice
        self.focus = 0

    def selection(self) -> DeviceSelection:
        """Return the devices with the levels the choice gives them now."""
        return ChosenRule(self.choice).select(self._devices)

    def move(self, steps: int) -> None:
        """Move the focus down by *steps*, from the last row to the first."""
        self.focus = (self.focus + steps) % len(self._devices)

    def raise_level(self, steps: int) -> None:
        """Move the level of the row by *steps*, no further than the first or the last level."""
        order = tuple(DeviceLevel)
        now = order.index(self.selection().devices[self.focus].level)
        level = order[max(0, min(len(order) - 1, now + steps))]
        self.choice = self._editor.level(self.choice, self._devices[self.focus], level)

    def make_main(self) -> None:
        """Make the device of the row the main one."""
        self.choice = self._editor.main(self.choice, self._devices[self.focus])

    def forget(self) -> None:
        """Leave the device of the row to the automatic rule."""
        self.choice = self._editor.forget(self.choice, self._devices[self.focus])
