# machine_device.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Describes one device of a machine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from .device_kind import DeviceKind


@final
@dataclass(frozen=True, slots=True)
class MachineDevice:
    """One device a kernel can run on; a value its driver does not state is left empty.

    Args:
        maker: Who made the GPU: ``nvidia``, ``amd`` or ``intel``; empty for a processor.
        architecture: What a kernel is compiled for, such as ``sm_86`` or ``gfx1200``.
        uuid: The driver's id of the device, as 32 lower-case hexadecimal digits.
        pci: Its address on the bus, such as ``0000:01:00.0``.
    """

    kind: DeviceKind
    name: str
    maker: str = ""
    architecture: str = ""
    memory_bytes: int = 0
    uuid: str = ""
    pci: str = ""

    def is_same(self, other: MachineDevice) -> bool:
        """Return whether both describe one physical device.

        The UUID decides where both have one, then the address, then the name. A machine has one
        processor, whatever each driver calls it.
        """
        if not (self.kind.is_gpu and other.kind.is_gpu):
            return self.kind is other.kind
        if self.maker != other.maker:
            return False
        if self.uuid and other.uuid:
            return self.uuid == other.uuid
        if self.pci and other.pci:
            return self.pci == other.pci
        architectures = {self.architecture, other.architecture} - {""}
        return self.name == other.name and len(architectures) < 2
