# adapter_devices.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Lists the GPUs of one maker from what the operating system says of its display adapters.

It answers on a machine whose driver is missing or says nothing, so it states no architecture.
"""

from __future__ import annotations

import re
import typing

from ...devices import DeviceKind, MachineDevice
from ..gpu_vendor import adapter_vendor, is_integrated_adapter

#: One line of ``lspci``: the address, the kind of controller, the name and the revision.
K_LSPCI = re.compile(r"((?:[0-9a-f]{4}:)?[0-9a-f]{2}:[0-9a-f]{2}\.[0-9a-f]) [^:]+: (.+?)"
                     r"(?: \(rev [0-9a-f]+\))?(?: \(prog-if .*\))?")

#: The name on the box, which ``lspci`` puts in brackets behind the name of the chip.
K_BOX_NAME = re.compile(r".*\S \[([^\]]+)\]")

#: How ``lspci`` writes each maker, with the short form that goes before a name.
K_COMPANIES = {
    "nvidia": ("NVIDIA Corporation", "NVIDIA"),
    "amd": ("Advanced Micro Devices, Inc. [AMD/ATI]", "AMD"),
    "intel": ("Intel Corporation", "Intel"),
}


def adapter_device(line: str) -> MachineDevice | None:
    """Return the GPU one display-adapter line names, or None when no known maker made it.

    Args:
        line: The name of a video controller, or a whole line of ``lspci``.
    """
    maker = adapter_vendor(line)
    if maker is None:
        return None
    kind = DeviceKind.INTEGRATED if is_integrated_adapter(line) else DeviceKind.CARD
    match = K_LSPCI.fullmatch(line.strip())
    if match is None:
        return MachineDevice(kind, line.strip(), maker)
    company, short = K_COMPANIES[maker]
    chip = match[2].removeprefix(company).strip()
    box = K_BOX_NAME.fullmatch(chip)
    return MachineDevice(kind, f"{short} {box[1] if box else chip}", maker,
                         pci=match[1] if match[1].count(":") == 2 else f"0000:{match[1]}")


@typing.final
class AdapterDevices:
    """The display adapters of one maker.

    Args:
        maker: The maker, such as ``amd``.
        read: Returns the display adapters of the machine, one to a line.
    """

    def __init__(self, maker: str, read: typing.Callable[[], str]) -> None:
        """Store the maker and what reads the adapters."""
        self._maker = maker
        self._read = read

    def devices(self) -> tuple[MachineDevice, ...]:
        """Return the adapters of the maker; empty when the machine names none."""
        found = (adapter_device(line) for line in self._read().splitlines())
        return tuple(device for device in found
                     if device is not None and device.maker == self._maker)
