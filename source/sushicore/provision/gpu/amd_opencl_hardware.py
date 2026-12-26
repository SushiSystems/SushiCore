# amd_opencl_hardware.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads which AMD cards a machine holds from AMD's OpenCL driver.

Windows has no topology folder as Linux does, but the display driver names each card by its ISA:
``gfx1100``.
"""

from __future__ import annotations

import re
import typing

from .amd_hardware import AmdHardware, strongest_first
from .opencl_gpu import OpenClGpu, read_opencl_gpus

#: An ISA at the start of a device name; what follows it, such as ``:xnack-``, states a mode.
K_ISA = re.compile(r"^gfx[0-9a-f]+")


def amd_cards(gpus: typing.Iterable[OpenClGpu]) -> AmdHardware | None:
    """Return the AMD cards among *gpus*, or None without one."""
    return strongest_first((match.group(), gpu.compute_units) for gpu in gpus
                           if (match := K_ISA.match(gpu.name)))


def query_opencl_hardware(
        read: typing.Callable[[], tuple[OpenClGpu, ...]] = read_opencl_gpus) -> AmdHardware | None:
    """Return the AMD cards of this machine, or None when its drivers report none.

    Args:
        read: Lists the GPUs of the machine's OpenCL drivers.
    """
    return amd_cards(read())
