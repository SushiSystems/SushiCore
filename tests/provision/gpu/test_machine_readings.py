# test_machine_readings.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that a machine is read once for every maker."""

from __future__ import annotations

import pytest

from sushicore.console_memory import RecordingConsole
from sushicore.proc_memory import RecordingRunner
from sushicore.provision.gpu.machine_readings import MachineReadings
from sushicore.provision.gpu.opencl_gpu import OpenClGpu

pytestmark = pytest.mark.small


def test_each_thing_is_read_when_first_asked_for_and_then_kept():
    """Counts the readings of two askers."""
    asked: list[str] = []
    gpu = OpenClGpu("gfx1200", 32)
    machine = MachineReadings(
        "windows", runner=RecordingRunner(RecordingConsole()),
        adapters=lambda: asked.append("adapters") or "AMD Radeon",
        opencl_gpus=lambda: asked.append("opencl") or (gpu,))
    assert asked == []
    assert (machine.adapters(), machine.adapters()) == ("AMD Radeon", "AMD Radeon")
    assert (machine.opencl_gpus(), machine.opencl_gpus()) == ((gpu,), (gpu,))
    assert asked == ["adapters", "opencl"]


def test_the_drivers_are_asked_through_the_runner():
    """Starts no program of its own."""
    runner = RecordingRunner(RecordingConsole()).script(0, ('{"name": "gfx1200", "compute_units": 32}',))
    assert MachineReadings("linux", runner=runner).opencl_gpus() == (OpenClGpu("gfx1200", 32),)
