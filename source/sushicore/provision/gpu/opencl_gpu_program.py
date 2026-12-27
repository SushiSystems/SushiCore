# opencl_gpu_program.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Prints each GPU of the machine's OpenCL drivers as one JSON object per line.

Run as ``python -m sushicore.provision.gpu.opencl_gpu_program`` by ``opencl_gpu``.
"""

from __future__ import annotations

import json
import typing

from .opencl_library import (
    K_DEVICE_NAME, K_DEVICE_TYPE_GPU, device_bytes, device_number, device_text, list_devices,
    list_platforms, open_opencl_library)

#: ``CL_DEVICE_MAX_COMPUTE_UNITS`` of the OpenCL headers.
K_DEVICE_MAX_COMPUTE_UNITS = 0x1002

#: ``CL_DEVICE_VENDOR_ID``, ``CL_DEVICE_GLOBAL_MEM_SIZE`` and ``CL_DEVICE_HOST_UNIFIED_MEMORY``.
K_DEVICE_VENDOR_ID, K_DEVICE_MEMORY, K_DEVICE_SHARES_MEMORY = 0x1001, 0x101F, 0x1035

#: ``CL_DEVICE_PCI_BUS_INFO_KHR``: domain, bus, device and function as four 32-bit numbers.
K_DEVICE_PCI = 0x410F

#: ``CL_DEVICE_TOPOLOGY_AMD``: 24 bytes, the last three are bus, device and function.
K_DEVICE_TOPOLOGY_AMD = 0x4037

#: ``CL_DEVICE_BOARD_NAME_AMD``: the name on the box, where the device name is the ISA.
K_DEVICE_BOARD_NAME_AMD = 0x4038


def _address(library: typing.Any, device: int) -> str:
    """Return the address of *device* on the bus, such as ``0000:03:00.0``, or an empty text."""
    whole = device_bytes(library, device, K_DEVICE_PCI, 16)
    if any(whole):
        domain, bus, slot, function = (int.from_bytes(whole[at:at + 4], "little")
                                       for at in range(0, 16, 4))
        return f"{domain:04x}:{bus:02x}:{slot:02x}.{function:x}"
    amd = device_bytes(library, device, K_DEVICE_TOPOLOGY_AMD, 24)
    return f"0000:{amd[21]:02x}:{amd[22]:02x}.{amd[23]:x}" if any(amd) else ""


def list_gpus(library: typing.Any) -> typing.Iterator[dict[str, object]]:
    """Yield what the drivers state about each GPU of every platform of *library*."""
    for place, platform in enumerate(list_platforms(library)):
        for device in list_devices(library, platform, K_DEVICE_TYPE_GPU):
            yield {"name": device_text(library, device, K_DEVICE_NAME),
                   "compute_units": device_number(library, device, K_DEVICE_MAX_COMPUTE_UNITS, 4),
                   "platform": place,
                   "vendor_id": device_number(library, device, K_DEVICE_VENDOR_ID, 4),
                   "board_name": device_text(library, device, K_DEVICE_BOARD_NAME_AMD),
                   "memory_bytes": device_number(library, device, K_DEVICE_MEMORY, 8),
                   "shares_memory": bool(device_number(library, device, K_DEVICE_SHARES_MEMORY, 4)),
                   "pci": _address(library, device)}


def main() -> int:
    """Print the GPUs of this machine; return 1 when it holds no OpenCL library."""
    library = open_opencl_library()
    if library is None:
        return 1
    for gpu in list_gpus(library):
        print(json.dumps(gpu), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
