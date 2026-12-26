# processor_devices.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Lists the processor of a machine as a device kernels run on."""

from __future__ import annotations

from collections.abc import Callable
from typing import final

from ..devices import DeviceKind, MachineDevice


@final
class ProcessorDevices:
    """The processor, which every machine has.

    Args:
        name: Returns the name the processor states.
    """

    def __init__(self, name: Callable[[], str]) -> None:
        """Store what reads the name."""
        self._name = name

    def devices(self) -> tuple[MachineDevice, ...]:
        """Return the processor alone; a machine with two of one model computes on them as one."""
        return (MachineDevice(DeviceKind.PROCESSOR, self._name()),)
