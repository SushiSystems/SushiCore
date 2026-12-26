# test_nvidia_devices.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests reading the GPUs ``nvidia-smi`` lists."""

from __future__ import annotations

import pytest

from sushicore.console_memory import RecordingConsole
from sushicore.devices import DeviceKind, MachineDevice
from sushicore.proc_memory import RecordingRunner
from sushicore.provision.gpu.nvidia_devices import NvidiaDevices, parse_devices

pytestmark = pytest.mark.small

K_ROW = ("NVIDIA GeForce RTX 3080, 8.6, GPU-11111111-2222-3333-4444-555555555555, "
         "00000000:01:00.0, 10240")


def test_each_row_is_a_gpu():
    """Asks for the columns it reads, and spells every value as a choice holds it."""
    runner = RecordingRunner(RecordingConsole()).script(0, (K_ROW,))
    assert NvidiaDevices(runner).devices() == (MachineDevice(
        DeviceKind.CARD, "NVIDIA GeForce RTX 3080", "nvidia", "sm_86", 10 << 30,
        "11111111222233334444555555555555", "0000:01:00.0"),)
    assert "--query-gpu=name,compute_cap,uuid,pci.bus_id,memory.total" in runner.commands[0].argv


def test_a_machine_without_the_driver_has_none():
    """Takes a missing program for no GPU."""
    assert NvidiaDevices(RecordingRunner(RecordingConsole()).script_missing()).devices() == ()


def test_what_the_driver_does_not_state_is_left_empty():
    """Reads the GPU of a Jetson, whose driver states neither memory nor address."""
    assert parse_devices("Orin (nvgpu), 8.7, [N/A], [N/A], [N/A]") == (
        MachineDevice(DeviceKind.INTEGRATED, "Orin (nvgpu)", "nvidia", "sm_87"),)


def test_a_line_that_is_no_row_is_left_out():
    """Goes on past a warning of the driver."""
    assert len(parse_devices("WARNING: infoROM is corrupted\n" + K_ROW)) == 1
