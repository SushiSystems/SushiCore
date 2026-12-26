# machine_devices.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Puts together what answers for the devices of this machine and for the choice of its user."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from ..devices import K_CHOICE_FILE, DeviceSource, EverySource, FileChoiceStore, SelectionReader
from ..environment import Environment, ProcessEnvironment
from .gpu.machine_readings import MachineReadings
from .gpu.registry import DEFAULT_REGISTRY, Registry
from .home import default_root
from .host import current_host
from .processor_devices import ProcessorDevices


def machine_devices(readings: MachineReadings,
                    registry: Registry = DEFAULT_REGISTRY) -> DeviceSource:
    """Return the source of every GPU a maker in *registry* knows, and of the processor.

    Args:
        readings: What the makers read the machine through.
    """
    makers = [spec.devices(readings) for spec in registry.all() if spec.devices is not None]
    return EverySource((*makers, ProcessorDevices(current_host().processor_name)))


def choice_store(user_home: Path | None = None) -> FileChoiceStore:
    """Return the store of the user's choice, which is one for every Sushi program.

    Args:
        user_home: The home directory of the user; the current user's when None.
    """
    return FileChoiceStore(default_root(user_home) / K_CHOICE_FILE)


def machine_selection(platform: str, warn: Callable[[str], None],
                      environment: Environment | None = None) -> SelectionReader:
    """Return the reader of the devices of this machine with their levels.

    Args:
        platform: The platform's name, such as ``windows``.
        warn: Takes one line for the person when the stored choice cannot be read.
        environment: The variables of the command; those of this process when None.
    """
    return SelectionReader(machine_devices(MachineReadings(platform)), choice_store(),
                           environment or ProcessEnvironment(), warn)
