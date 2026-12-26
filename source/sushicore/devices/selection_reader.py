# selection_reader.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Answers which devices of this machine count, and how far."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import final

from ..environment import Environment
from .automatic_rule import AutomaticRule
from .choice_store import ChoiceStore
from .chosen_rule import ChosenRule
from .device_selection import DeviceSelection
from .device_source import DeviceSource
from .errors import ChoiceFormatError
from .every_device_rule import EveryDeviceRule
from .machine_device import MachineDevice
from .named_rule import NamedRule
from .selection_rule import SelectionRule

#: Names the devices of one command and of what it starts, over the stored choice.
K_RUN_VARIABLE = "SUSHI_DEVICES"

#: The words of :data:`K_RUN_VARIABLE` that name a rule and no device.
K_RULES: dict[str, Callable[[], SelectionRule]] = {"auto": AutomaticRule, "all": EveryDeviceRule}


@final
class SelectionReader:
    """Joins the devices of the machine with the strongest choice there is for them."""

    def __init__(self, source: DeviceSource, store: ChoiceStore, environment: Environment,
                 warn: Callable[[str], None]) -> None:
        """Keep where the devices and the choices come from.

        Args:
            warn: Takes one line for the person when a stored choice cannot be read.
        """
        self._source = source
        self._store = store
        self._environment = environment
        self._warn = warn

    def read(self) -> DeviceSelection:
        """Return the devices with their levels.

        Raises:
            UnknownDeviceError: When the variable names a device the machine does not have.
        """
        return self.select(self._source.devices())

    def select(self, devices: Sequence[MachineDevice]) -> DeviceSelection:
        """Return *devices* with the levels they have on this machine.

        Raises:
            UnknownDeviceError: When the variable names none of them.
        """
        return self._rule().select(devices)

    def _rule(self) -> SelectionRule:
        """Return the rule of the variable, else of the stored choice."""
        words = [word for part in (self._environment.get(K_RUN_VARIABLE) or "").split(",")
                 if (word := part.strip())]
        if len(words) == 1 and words[0].lower() in K_RULES:
            return K_RULES[words[0].lower()]()
        if words:
            return NamedRule(words)
        try:
            return ChosenRule(self._store.read())
        except ChoiceFormatError as error:
            self._warn(f"The choice of devices in {self._store.where()} is not used: {error}.")
            return AutomaticRule()
