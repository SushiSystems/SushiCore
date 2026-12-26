# machine_probe.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Declares what reads the machine, and chooses it for the running operating system."""

from __future__ import annotations

import os
import platform
import sys
from typing import Protocol, final

from ..record.model import Machine, Processor


class MachineProbe(Protocol):
    """Reads what the operating system states about the machine."""

    def read(self) -> Machine:
        """Returns the machine; a value the system does not state is left empty."""
        ...


@final
class PlainMachineProbe:
    """Reads what Python itself knows, for a system with no probe of its own."""

    def read(self) -> Machine:
        """Returns the machine; a value the system does not state is left empty."""
        return Machine(platform.system(), platform.release(), Processor(
            name=platform.processor(), architecture=platform.machine(), threads=os.cpu_count() or 0))


def current_probe(system: str = sys.platform) -> MachineProbe:
    """Returns the probe of the operating system *system*, as `sys.platform` names it."""
    if system == "win32":
        from .windows_machine import WindowsMachineProbe

        return WindowsMachineProbe()
    if system.startswith("linux"):
        from .linux_machine import LinuxMachineProbe

        return LinuxMachineProbe()
    return PlainMachineProbe()
