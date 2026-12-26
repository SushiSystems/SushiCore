# test_adapter_devices.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests reading GPUs off the display adapters an operating system names."""

from __future__ import annotations

import pytest

from sushicore.devices import DeviceKind, MachineDevice
from sushicore.provision.gpu.adapter_devices import AdapterDevices, adapter_device

pytestmark = pytest.mark.small

K_CARD, K_INTEGRATED = DeviceKind.CARD, DeviceKind.INTEGRATED


@pytest.mark.parametrize(("line", "device"), [
    ("01:00.0 VGA compatible controller: NVIDIA Corporation GA102 [GeForce RTX 3080 Ti] (rev a1)",
     MachineDevice(K_CARD, "NVIDIA GeForce RTX 3080 Ti", "nvidia", pci="0000:01:00.0")),
    ("0001:03:00.0 Display controller: Advanced Micro Devices, Inc. [AMD/ATI] Navi 31 "
     "[Radeon RX 7900 XT/7900 XTX/7900M] (rev c8)",
     MachineDevice(K_CARD, "AMD Radeon RX 7900 XT/7900 XTX/7900M", "amd", pci="0001:03:00.0")),
    ("11:00.0 VGA compatible controller: Advanced Micro Devices, Inc. [AMD/ATI] Raphael (rev c4)",
     MachineDevice(K_INTEGRATED, "AMD Raphael", "amd", pci="0000:11:00.0")),
    ("00:02.0 VGA compatible controller: Intel Corporation Raptor Lake-P [Iris Xe Graphics] "
     "(rev 04) (prog-if 00 [VGA controller])",
     MachineDevice(K_INTEGRATED, "Intel Iris Xe Graphics", "intel", pci="0000:00:02.0")),
    ("Intel(R) Arc(TM) A770 Graphics", MachineDevice(K_CARD, "Intel(R) Arc(TM) A770 Graphics", "intel")),
    ("AMD Radeon(TM) Graphics", MachineDevice(K_INTEGRATED, "AMD Radeon(TM) Graphics", "amd")),
    ("Microsoft Basic Display Adapter", None), ("", None),
])
def test_a_line_names_its_gpu(line, device):
    """Reads whole lines of lspci and the plain names Windows gives."""
    assert adapter_device(line) == device


def test_only_the_adapters_of_the_maker_are_listed():
    """Leaves out the other makers and a line without one."""
    source = AdapterDevices("amd", lambda: "NVIDIA GeForce RTX 3080\nAMD Radeon RX 9060 XT\nother")
    assert [device.name for device in source.devices()] == ["AMD Radeon RX 9060 XT"]
