# opencl_devices.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Lists the GPUs of one maker through the OpenCL drivers of the machine."""

from __future__ import annotations

import typing

from ...devices import DeviceKind, MachineDevice
from .amd_opencl_hardware import K_ISA
from .opencl_gpu import OpenClGpu, read_opencl_gpus

#: The number of each maker on the bus.
K_VENDOR_IDS = {"nvidia": 0x10DE, "amd": 0x1002, "intel": 0x8086}


def _device(gpu: OpenClGpu, maker: str) -> MachineDevice:
    """Return *gpu* as a device of *maker*."""
    isa = K_ISA.match(gpu.name)
    return MachineDevice(DeviceKind.INTEGRATED if gpu.shares_memory else DeviceKind.CARD,
                         gpu.board_name or gpu.name, maker, isa.group() if isa else "",
                         gpu.memory_bytes, pci=gpu.pci)


@typing.final
class OpenClDevices:
    """The GPUs of one maker that an OpenCL driver knows.

    Args:
        maker: The maker, such as ``amd``.
        read: Lists the GPUs of the machine's OpenCL drivers.
    """

    def __init__(self, maker: str,
                 read: typing.Callable[[], tuple[OpenClGpu, ...]] = read_opencl_gpus) -> None:
        """Store the maker and what reads the drivers."""
        self._maker = maker
        self._read = read

    def devices(self) -> tuple[MachineDevice, ...]:
        """Return the GPUs of the maker, one that two of its drivers list only once."""
        found: list[tuple[int, MachineDevice]] = []
        for gpu in self._read():
            if gpu.vendor_id != K_VENDOR_IDS[self._maker]:
                continue
            device = _device(gpu, self._maker)
            if not any(driver != gpu.platform and device.is_same(known) for driver, known in found):
                found.append((gpu.platform, device))
        return tuple(device for _, device in found)
