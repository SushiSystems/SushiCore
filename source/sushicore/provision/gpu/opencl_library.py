# opencl_library.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Asks the OpenCL library of the machine for its devices and what a driver states about each."""

from __future__ import annotations

import ctypes
import ctypes.util
import typing

#: Seconds a program may take to load every driver of the machine.
K_QUERY_TIMEOUT = 60

#: ``CL_DEVICE_TYPE_CPU`` and ``CL_DEVICE_TYPE_GPU`` of the OpenCL headers.
K_DEVICE_TYPE_CPU, K_DEVICE_TYPE_GPU = 1 << 1, 1 << 2

#: ``CL_DEVICE_NAME`` of the OpenCL headers.
K_DEVICE_NAME = 0x102B

#: ``CL_PLATFORM_NAME`` of the OpenCL headers.
K_PLATFORM_NAME = 0x0902

#: Bytes a name may take.
K_NAME_BYTES = 512


def open_opencl_library() -> typing.Any | None:
    """Return the OpenCL library of this machine, or ``None`` when it holds none."""
    path = ctypes.util.find_library("OpenCL")
    return None if path is None else ctypes.CDLL(path)


def list_platforms(library: typing.Any) -> list[int]:
    """Return the handles of the platforms, one per driver."""
    return _handles(library.clGetPlatformIDs)


def list_devices(library: typing.Any, platform: int, kind: int) -> list[int]:
    """Return the handles of the devices of *kind* that *platform* runs on."""
    return _handles(library.clGetDeviceIDs, ctypes.c_void_p(platform), ctypes.c_uint64(kind))


def platform_name(library: typing.Any, platform: int) -> str:
    """Return the name of *platform*, empty when it gives none."""
    return _text(library.clGetPlatformInfo, platform, K_PLATFORM_NAME)


def device_text(library: typing.Any, device: int, what: int) -> str:
    """Return the text *what* of *device*, empty when the driver gives none."""
    return _text(library.clGetDeviceInfo, device, what)


def device_bytes(library: typing.Any, device: int, what: int, size: int) -> bytes:
    """Return the *size* bytes of *what* of *device*, empty when the driver does not know it."""
    value = (ctypes.c_ubyte * size)()
    failed = library.clGetDeviceInfo(ctypes.c_void_p(device), ctypes.c_uint32(what),
                                     ctypes.c_size_t(size), value, None)
    return b"" if failed else bytes(value)


def device_number(library: typing.Any, device: int, what: int, size: int) -> int:
    """Return the number *what* of *device*, 0 when the driver gives none."""
    return int.from_bytes(device_bytes(library, device, what, size), "little")


def _handles(count: typing.Callable[..., int], *leading: object) -> list[int]:
    """Return the handles an OpenCL listing function gives after *leading*; empty when it fails."""
    found = ctypes.c_uint32(0)
    if count(*leading, 0, None, ctypes.byref(found)) != 0 or not found.value:
        return []
    handles = (ctypes.c_void_p * found.value)()
    if count(*leading, found.value, handles, None) != 0:
        return []
    return [handle for handle in handles if handle]


def _text(ask: typing.Callable[..., int], handle: int, what: int) -> str:
    """Return the text the OpenCL function *ask* gives for *what* of *handle*."""
    text = ctypes.create_string_buffer(K_NAME_BYTES)
    ask(ctypes.c_void_p(handle), ctypes.c_uint32(what), ctypes.c_size_t(K_NAME_BYTES), text, None)
    return text.value.decode("utf-8", errors="replace").strip()
