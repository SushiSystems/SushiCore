# machine_device_chooser.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Puts together the service behind ``<cli> devices`` for this machine."""

from __future__ import annotations

import platform
from typing import Any

from .device_chooser import DeviceChooser
from .device_picker import TerminalDevicePicker
from .environment import ProcessEnvironment
from .provision.config import ProvisionSettings
from .provision.gpu.machine_readings import MachineReadings
from .provision.machine_devices import choice_store, machine_devices
from .provision.registered_toolkits import RegisteredToolkits
from .tree_size import tree_size


def machine_device_chooser(program: str, console: Any, *, setup: str = "setup") -> DeviceChooser:
    """Return the chooser of this machine's devices; no driver is asked before the command runs.

    Args:
        program: The CLI's command, such as ``sb``.
        console: The CLI's console.
        setup: The word of the program's command that installs a toolkit; empty when it has none.
    """
    name = platform.system().lower()
    return DeviceChooser(
        program=program, console=console, source=machine_devices(MachineReadings(name)),
        store=choice_store(), environment=ProcessEnvironment(),
        picker=TerminalDevicePicker(console),
        toolkits=RegisteredToolkits(ProvisionSettings(platform=name)),
        setup=setup, folder_size=tree_size)
