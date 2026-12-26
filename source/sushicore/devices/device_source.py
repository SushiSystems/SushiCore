# device_source.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Lists the devices of a machine through whatever knows them."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol, final

from .machine_device import MachineDevice


class DeviceSource(Protocol):
    """Lists devices, such as those of one driver."""

    def devices(self) -> tuple[MachineDevice, ...]:
        """Return the devices; empty when there is none, or no driver that knows them."""
        ...


@final
class EverySource:
    """Joins the devices of several sources, in the order of the sources."""

    def __init__(self, sources: Sequence[DeviceSource]) -> None:
        """Keep the sources; no two of them list the same device."""
        self._sources = tuple(sources)

    def devices(self) -> tuple[MachineDevice, ...]:
        """Return the devices of every source."""
        return tuple(device for source in self._sources for device in source.devices())


@final
class FirstSource:
    """Asks several sources for the same devices and takes the first that knows any."""

    def __init__(self, sources: Sequence[DeviceSource]) -> None:
        """Keep the sources, the one that states the most first."""
        self._sources = tuple(sources)

    def devices(self) -> tuple[MachineDevice, ...]:
        """Return the devices of the first source that lists one."""
        return next((found for source in self._sources if (found := source.devices())), ())
