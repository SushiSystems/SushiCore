# test_machine_devices.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the devices every maker brings together."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.console_memory import RecordingConsole
from sushicore.devices import AutomaticRule, DeviceKind
from sushicore.proc_memory import RecordingRunner
from sushicore.provision.gpu.machine_readings import MachineReadings
from sushicore.provision.gpu.opencl_gpu import OpenClGpu
from sushicore.provision.machine_devices import choice_store, machine_devices

pytestmark = pytest.mark.small

K_SMI_ROW = "NVIDIA GeForce RTX 3080, 8.6, GPU-11111111-2222-3333-4444-555555555555, 00000000:01:00.0, 10240"
K_RADEON = OpenClGpu("gfx1200", 32, 1, 0x1002, "AMD Radeon RX 9060 XT", 16 << 30)


def _readings(runner: RecordingRunner, *gpus: OpenClGpu) -> MachineReadings:
    """Return a Windows machine with the display adapters of three makers."""
    return MachineReadings("windows", runner=runner, opencl_gpus=lambda: gpus, adapters=lambda: (
        "NVIDIA GeForce RTX 3080\nAMD Radeon RX 9060 XT\nIntel(R) UHD Graphics 770"))


def test_the_gpus_of_every_maker_and_the_processor_are_listed():
    """Takes the driver's word where there is one, and the adapter where Intel's driver is missing."""
    runner = RecordingRunner(RecordingConsole()).script(0, (K_SMI_ROW,))
    devices = machine_devices(_readings(runner, K_RADEON)).devices()
    assert [(device.maker, device.architecture, device.kind) for device in devices] == [
        ("nvidia", "sm_86", DeviceKind.CARD), ("amd", "gfx1200", DeviceKind.CARD),
        ("intel", "", DeviceKind.INTEGRATED), ("", "", DeviceKind.PROCESSOR)]
    assert devices[-1].name


def test_a_machine_without_drivers_still_names_its_cards():
    """Lets a first setup know which toolkits to install."""
    runner = RecordingRunner(RecordingConsole()).script_missing()
    devices = machine_devices(_readings(runner)).devices()
    assert [(d.maker, d.name) for d in devices if d.kind is DeviceKind.CARD] == [
        ("nvidia", "NVIDIA GeForce RTX 3080"), ("amd", "AMD Radeon RX 9060 XT")]


def test_the_choice_is_in_the_home_of_the_user():
    """Names one file for every program, wherever the toolchains are."""
    assert choice_store(Path("home")).where() == "home/.sushisystems/devices.txt"


@pytest.mark.parametrize(("adapters", "makers"), [
    (("NVIDIA GeForce RTX 3080", "AMD Radeon RX 9060 XT"), ("amd", "nvidia")),
    (("AMD Radeon RX 9060 XT", "NVIDIA GeForce RTX 3080", "AMD Radeon(TM) Graphics"),
     ("amd", "nvidia")),
    (("Intel(R) Arc(TM) B580 Graphics", "NVIDIA GeForce RTX 4090"), ("intel", "nvidia")),
    (("AMD Radeon RX 7900 XTX", "Intel(R) Arc(TM) A770 Graphics"), ("amd", "intel")),
    (("NVIDIA GeForce RTX 3080", "AMD Radeon RX 9060 XT", "Intel(R) Arc(TM) B580 Graphics"),
     ("amd", "intel", "nvidia")),
    (("NVIDIA GeForce RTX 3080", "NVIDIA GeForce RTX 5090"), ("nvidia",)),
    (("NVIDIA GeForce RTX 4070 Laptop GPU", "AMD Radeon(TM) 780M"), ("nvidia",)),
    (("Intel(R) Arc(TM) B580 Graphics", "Intel(R) UHD Graphics 770"), ("intel",)),
    (("AMD Radeon(TM) Graphics",), ("amd",)), (("Intel(R) UHD Graphics 770",), ("intel",)),
    (("Microsoft Basic Display Adapter",), ()),
])
def test_a_fresh_machine_gets_the_toolkit_of_every_maker_of_a_card(adapters, makers):
    """A GPU inside the processor counts where it is the only one, and changes nothing elsewhere."""
    runner = RecordingRunner(RecordingConsole()).script_missing()
    machine = MachineReadings("windows", runner=runner, opencl_gpus=lambda: (),
                              adapters=lambda: "\n".join(adapters))
    assert AutomaticRule().select(machine_devices(machine).devices()).makers() == makers
