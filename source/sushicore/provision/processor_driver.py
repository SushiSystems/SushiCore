# processor_driver.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the OpenCL driver of the processor that ``setup`` unpacked."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from .dependency_home import DependencyHome
from .home import installed_toolchain
from .processor_driver_layout import IProcessorDriverLayout, ProcessorDriver
from .processor_driver_linux import LinuxProcessorDriverLayout
from .processor_driver_windows import WindowsProcessorDriverLayout
from .toolchains.stamp import TOOLCHAIN_STAMP

#: The manifest entry of the driver, and its folder among the toolchains.
K_PROCESSOR_DRIVER = "intel-opencl-rt"

#: The file ``setup`` writes last, so a folder that holds it is whole.
K_DRIVER_STAMP = Path(TOOLCHAIN_STAMP)

K_LAYOUTS: Mapping[str, IProcessorDriverLayout] = {
    "windows": WindowsProcessorDriverLayout(),
    "linux": LinuxProcessorDriverLayout(),
}


def driver_in(root: Path, layout: IProcessorDriverLayout) -> ProcessorDriver | None:
    """Return the driver unpacked at *root*, or None when one of its two libraries is absent."""
    found = [min(root.rglob(name), default=None)
             for name in (layout.library, layout.threading_library)]
    library, threading_library = found
    if library is None or threading_library is None:
        return None
    return ProcessorDriver(root, library, threading_library)


def find_processor_driver(platform: str, home: DependencyHome | None = None, *,
                          layouts: Mapping[str, IProcessorDriverLayout] = K_LAYOUTS,
                          ) -> ProcessorDriver | None:
    """Return the driver ``setup`` unpacked for *platform*, or None.

    Args:
        home: The home whose roots are searched; the default home when ``None``.
    """
    layout = layouts.get(platform)
    stamp = installed_toolchain(K_PROCESSOR_DRIVER, K_DRIVER_STAMP, home=home)
    return driver_in(stamp.parent, layout) if layout is not None and stamp is not None else None
