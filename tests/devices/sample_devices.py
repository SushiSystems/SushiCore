# sample_devices.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Provides the devices the tests of this folder share."""

from __future__ import annotations

from sushicore.devices import (
    DeviceKind, DeviceLevel, DeviceSelection, MachineDevice, SelectedDevice,
)

GEFORCE = MachineDevice(DeviceKind.CARD, "NVIDIA GeForce RTX 3080", "nvidia", "sm_86", 10 << 30,
                        "11111111222233334444555555555555", "0000:01:00.0")
GEFORCE_TI = MachineDevice(DeviceKind.CARD, "NVIDIA GeForce RTX 3080 Ti", "nvidia", "sm_86", 12 << 30,
                           "99999999222233334444555555555555", "0000:02:00.0")
RADEON = MachineDevice(DeviceKind.CARD, "AMD Radeon(TM) RX 9060 XT", "amd", "gfx1200", 16 << 30,
                       pci="0000:03:00.0")
PROCESSOR_GPU = MachineDevice(DeviceKind.INTEGRATED, "AMD Radeon(TM) Graphics", "amd", "gfx1036",
                              12 << 30, pci="0000:11:00.0")
PROCESSOR = MachineDevice(DeviceKind.PROCESSOR, "AMD Ryzen 5 7600X 6-Core Processor")
DESK = (GEFORCE, RADEON, PROCESSOR_GPU, PROCESSOR)
ARC = MachineDevice(DeviceKind.CARD, "Intel(R) Arc(TM) B580 Graphics", "intel", "", 12 << 30,
                    pci="0000:04:00.0")


def shared(*devices: MachineDevice) -> DeviceSelection:
    """Return a machine whose every device a person set to share."""
    return DeviceSelection(tuple(SelectedDevice(device, DeviceLevel.SHARE) for device in devices))
