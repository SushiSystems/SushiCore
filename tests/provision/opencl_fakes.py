# opencl_fakes.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""An OpenCL library in memory, for the tests of the programs that ask one."""

from __future__ import annotations

import ctypes

#: The kinds of a device, and the answers of a driver that has none or does not know a question.
K_CPU, K_GPU, K_NO_DEVICE, K_UNKNOWN = 2, 4, -1, -30

#: The number the OpenCL headers give the name of a platform.
K_PLATFORM_NAME = 0x0902


class OpenClDouble:
    """The OpenCL functions the program calls, over devices of one kind given by platform."""

    def __init__(self, platforms: list[list[dict[int, bytes]]], kind: int = K_GPU) -> None:
        """Numbers the platforms from 1 and the devices of a platform from ten times that."""
        self._kind = kind
        self._platforms = {index: {index * 10 + place: gpu for place, gpu in enumerate(gpus)}
                           for index, gpus in enumerate(platforms, start=1)}
        self._devices = {handle: gpu for gpus in self._platforms.values()
                         for handle, gpu in gpus.items()}

    @staticmethod
    def _list(handles, capacity, out, count) -> int:
        """Writes the handles or their number, as the listing functions do."""
        if out is None:
            count._obj.value = len(handles)
        else:
            out[:capacity] = list(handles)
        return 0

    def clGetPlatformIDs(self, capacity, out, count) -> int:
        """Lists the platforms."""
        return self._list(self._platforms, capacity, out, count)

    def clGetDeviceIDs(self, platform, kind, capacity, out, count) -> int:
        """Lists the devices of a platform, or fails on one without any."""
        assert kind.value == self._kind
        devices = self._platforms[platform.value]
        return self._list(devices, capacity, out, count) if devices else K_NO_DEVICE

    def clGetPlatformInfo(self, platform, what, size, out, written) -> int:
        """Writes the name of a platform, which holds its number."""
        assert what.value == K_PLATFORM_NAME
        name = f"platform {platform.value}\0".encode()
        ctypes.memmove(out, name, len(name))
        return 0

    def clGetDeviceInfo(self, device, what, size, out, written) -> int:
        """Writes the bytes a device has for a question, or refuses one it does not know."""
        answer = self._devices[device.value].get(what.value)
        if answer is None or len(answer) > size.value:
            return K_UNKNOWN
        ctypes.memmove(out, answer, len(answer))
        return 0
