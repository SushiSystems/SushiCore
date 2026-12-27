# opencl_processor_program.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Prints the processor once per OpenCL driver that runs on it, as one JSON object per line.

Run as ``python -m sushicore.provision.opencl_processor_program`` by ``opencl_processors``.
"""

from __future__ import annotations

import json
import typing

from .gpu.opencl_library import (
    K_DEVICE_NAME, K_DEVICE_TYPE_CPU, device_text, list_devices, list_platforms,
    open_opencl_library, platform_name)

#: ``CL_DRIVER_VERSION`` of the OpenCL headers.
K_DRIVER_VERSION = 0x102D


def list_processors(library: typing.Any) -> typing.Iterator[dict[str, object]]:
    """Yield the processor once per platform of *library* that runs on it."""
    for platform in list_platforms(library):
        for device in list_devices(library, platform, K_DEVICE_TYPE_CPU):
            yield {"name": device_text(library, device, K_DEVICE_NAME),
                   "driver": platform_name(library, platform),
                   "version": device_text(library, device, K_DRIVER_VERSION)}


def main() -> int:
    """Print the processors of this machine; return 1 when it holds no OpenCL library."""
    library = open_opencl_library()
    if library is None:
        return 1
    for processor in list_processors(library):
        print(json.dumps(processor), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
