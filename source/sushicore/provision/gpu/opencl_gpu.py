# opencl_gpu.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads the GPUs the machine's OpenCL drivers report, through a program of its own.

Every vendor's display driver brings its OpenCL driver, so nothing has to be installed to ask. The
question runs in ``opencl_gpu_program``, whose end a faulty driver decides and not the caller's.
"""

from __future__ import annotations

import dataclasses
import json
import logging
import sys
import typing

from ...proc import CommandRunner
from ...quiet_runner import quiet_runner

_log = logging.getLogger(__name__)

#: The module that lists the GPUs when run as a program.
K_PROGRAM = "sushicore.provision.gpu.opencl_gpu_program"

#: Seconds the program may take to load every driver of the machine.
K_QUERY_TIMEOUT = 60


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class OpenClGpu:
    """One GPU as its OpenCL driver describes it.

    Args:
        name: The device name; AMD's driver gives the ISA, such as ``gfx1100``.
        compute_units: The number of its compute units, 0 when the driver gives none.
        platform: The place of its driver among the drivers of the machine.
        vendor_id: The maker's number on the bus, such as ``0x1002`` for AMD.
        board_name: The name on the box, which AMD's driver states beside the ISA.
        shares_memory: Whether it computes in the memory of the processor.
        pci: Its address on the bus, such as ``0000:03:00.0``.
    """

    name: str
    compute_units: int
    platform: int = 0
    vendor_id: int = 0
    board_name: str = ""
    memory_bytes: int = 0
    shares_memory: bool = False
    pci: str = ""


def parse_gpus(text: str) -> tuple[OpenClGpu, ...]:
    """Return the GPUs *text* lists, one JSON object per line; other lines are left out."""
    gpus = []
    for line in text.splitlines():
        if not line.startswith("{"):
            continue
        try:
            entry = json.loads(line)
            gpus.append(OpenClGpu(
                str(entry["name"]), int(entry["compute_units"]), int(entry.get("platform", 0)),
                int(entry.get("vendor_id", 0)), str(entry.get("board_name", "")),
                int(entry.get("memory_bytes", 0)), bool(entry.get("shares_memory", False)),
                str(entry.get("pci", ""))))
        except (ValueError, KeyError, TypeError) as error:
            _log.info("an OpenCL device line could not be read (%s): %s", error, line)
    return tuple(gpus)


def read_opencl_gpus(runner: CommandRunner | None = None) -> tuple[OpenClGpu, ...]:
    """Return the GPUs of this machine; empty without an OpenCL driver.

    Args:
        runner: Runs the program; the quiet runner when ``None``.
    """
    command = [sys.executable, "-m", K_PROGRAM]
    code, out, err = (runner or quiet_runner()).capture(command, timeout=K_QUERY_TIMEOUT)
    if code != 0:
        _log.info("the OpenCL drivers did not answer to the end (exit %d: %s)", code, err.strip())
    return parse_gpus(out)
