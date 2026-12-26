# device_picker_memory.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Provides a picker that answers what it was given."""

from __future__ import annotations

from collections.abc import Sequence
from typing import final

from .devices import DeviceChoice, MachineDevice


@final
class InMemoryDevicePicker:
    """Answers one choice, or None for a person who cancels, and keeps what it was asked with."""

    def __init__(self, answer: DeviceChoice | None = None) -> None:
        """Keep the answer."""
        self._answer = answer
        self.asked: list[tuple[tuple[MachineDevice, ...], DeviceChoice]] = []

    def pick(self, devices: Sequence[MachineDevice], choice: DeviceChoice) -> DeviceChoice | None:
        """Return the answer."""
        self.asked.append((tuple(devices), choice))
        return self._answer
