# opencl_gpu_program.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Prints each GPU of the machine's OpenCL drivers as one JSON object per line.

Run as ``python -m sushicore.provision.gpu.opencl_gpu_program`` by ``opencl_gpu``.
"""

from __future__ import annotations

import ctypes
import ctypes.util
import json
import typing

#: ``CL_DEVICE_TYPE_GPU`` of the OpenCL headers.
K_DEVICE_TYPE_GPU = 1 << 2

#: ``CL_DEVICE_NAME`` of the OpenCL headers.
K_DEVICE_NAME = 0x102B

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

#: Bytes a device name may take.
K_NAME_BYTES = 512


def _handles(count: typing.Callable[..., int], *leading: object) -> list[int]:
    """Return the handles an OpenCL listing function gives after *leading*; empty when it fails."""
    found = ctypes.c_uint32(0)
    if count(*leading, 0, None, ctypes.byref(found)) != 0 or not found.value:
        return []
    handles = (ctypes.c_void_p * found.value)()
    if count(*leading, found.value, handles, None) != 0:
        return []
    return [handle for handle in handles if handle]


def _text(library: typing.Any, device: int, what: int) -> str:
    """Return the text *what* of *device*, empty when the driver gives none."""
    text = ctypes.create_string_buffer(K_NAME_BYTES)
    library.clGetDeviceInfo(ctypes.c_void_p(device), ctypes.c_uint32(what),
                            ctypes.c_size_t(K_NAME_BYTES), text, None)
    return text.value.decode("utf-8", errors="replace").strip()


def _bytes(library: typing.Any, device: int, what: int, size: int) -> bytes:
    """Return the *size* bytes of *what* of *device*, empty when the driver does not know it."""
    value = (ctypes.c_ubyte * size)()
    failed = library.clGetDeviceInfo(ctypes.c_void_p(device), ctypes.c_uint32(what),
                                     ctypes.c_size_t(size), value, None)
    return b"" if failed else bytes(value)


def _number(library: typing.Any, device: int, what: int, size: int) -> int:
    """Return the number *what* of *device*, 0 when the driver gives none."""
    return int.from_bytes(_bytes(library, device, what, size), "little")


def _address(library: typing.Any, device: int) -> str:
    """Return the address of *device* on the bus, such as ``0000:03:00.0``, or an empty text."""
    whole = _bytes(library, device, K_DEVICE_PCI, 16)
    if any(whole):
        domain, bus, slot, function = (int.from_bytes(whole[at:at + 4], "little")
                                       for at in range(0, 16, 4))
        return f"{domain:04x}:{bus:02x}:{slot:02x}.{function:x}"
    amd = _bytes(library, device, K_DEVICE_TOPOLOGY_AMD, 24)
    return f"0000:{amd[21]:02x}:{amd[22]:02x}.{amd[23]:x}" if any(amd) else ""


def list_gpus(library: typing.Any) -> typing.Iterator[dict[str, object]]:
    """Yield what the drivers state about each GPU of every platform of *library*."""
    for place, platform in enumerate(_handles(library.clGetPlatformIDs)):
        for device in _handles(library.clGetDeviceIDs, ctypes.c_void_p(platform),
                               ctypes.c_uint64(K_DEVICE_TYPE_GPU)):
            yield {"name": _text(library, device, K_DEVICE_NAME),
                   "compute_units": _number(library, device, K_DEVICE_MAX_COMPUTE_UNITS, 4),
                   "platform": place,
                   "vendor_id": _number(library, device, K_DEVICE_VENDOR_ID, 4),
                   "board_name": _text(library, device, K_DEVICE_BOARD_NAME_AMD),
                   "memory_bytes": _number(library, device, K_DEVICE_MEMORY, 8),
                   "shares_memory": bool(_number(library, device, K_DEVICE_SHARES_MEMORY, 4)),
                   "pci": _address(library, device)}


def main() -> int:
    """Print the GPUs of this machine; return 1 when it holds no OpenCL library."""
    path = ctypes.util.find_library("OpenCL")
    if path is None:
        return 1
    for gpu in list_gpus(ctypes.CDLL(path)):
        print(json.dumps(gpu), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
