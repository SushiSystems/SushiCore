# test_opencl_devices.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests reading the GPUs of one maker off the OpenCL drivers."""

from __future__ import annotations

import pytest

from sushicore.devices import DeviceKind, MachineDevice
from sushicore.provision.gpu.opencl_devices import OpenClDevices
from sushicore.provision.gpu.opencl_gpu import OpenClGpu

pytestmark = pytest.mark.small

K_RADEON = OpenClGpu("gfx1200", 32, 1, 0x1002, "AMD Radeon RX 9060 XT", 16 << 30, False,
                     "0000:03:00.0")
K_PROCESSOR_GPU = OpenClGpu("gfx1036", 1, 1, 0x1002, "AMD Radeon(TM) Graphics", 12 << 30, True,
                            "0000:11:00.0")
K_ARC = OpenClGpu("Intel(R) Arc(TM) A770 Graphics", 512, 0, 0x8086, "", 16 << 30, False,
                  "0000:04:00.0")


def test_amd_gpus_carry_the_name_on_the_box_and_their_isa():
    """Tells a card from the GPU inside the processor by the memory it computes in."""
    assert OpenClDevices("amd", lambda: (K_ARC, K_RADEON, K_PROCESSOR_GPU)).devices() == (
        MachineDevice(DeviceKind.CARD, "AMD Radeon RX 9060 XT", "amd", "gfx1200", 16 << 30,
                      pci="0000:03:00.0"),
        MachineDevice(DeviceKind.INTEGRATED, "AMD Radeon(TM) Graphics", "amd", "gfx1036", 12 << 30,
                      pci="0000:11:00.0"))


def test_an_intel_gpu_has_no_architecture_of_its_own():
    """Runs the portable image, so there is nothing to name for a compiler."""
    assert OpenClDevices("intel", lambda: (K_ARC, K_RADEON)).devices() == (
        MachineDevice(DeviceKind.CARD, "Intel(R) Arc(TM) A770 Graphics", "intel", "", 16 << 30,
                      pci="0000:04:00.0"),)


def test_a_gpu_two_drivers_list_counts_once():
    """Takes the first driver's word where an old driver is still installed beside a new one."""
    again = OpenClGpu("gfx1200", 32, 2, 0x1002, "Radeon", 8 << 30, False, "0000:03:00.0")
    assert [device.memory_bytes for device in OpenClDevices("amd", lambda: (
        K_RADEON, again)).devices()] == [16 << 30]


def test_two_equal_cards_of_one_driver_are_two():
    """Counts both where the driver states no address."""
    card = OpenClGpu("gfx1200", 32, 1, 0x1002, "AMD Radeon RX 9060 XT", 16 << 30)
    assert len(OpenClDevices("amd", lambda: (card, card)).devices()) == 2
