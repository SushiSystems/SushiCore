# processor_driver_state.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Says which OpenCL driver makes the processor of this machine a SYCL device."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import final

from .dependency_home import DependencyHome
from .opencl_processors import OpenClProcessor
from .processor_driver import find_processor_driver
from .processor_driver_layout import ProcessorDriver
from .toolchains.stamp import read_toolchain_stamp


@final
@dataclass(frozen=True, slots=True)
class ProcessorDriverState:
    """The drivers of the processor on one machine.

    Args:
        fetched: The driver ``setup`` unpacked, which a program started by a CLI uses.
        registered: The processor as each driver of the machine itself reports it.
    """

    fetched: ProcessorDriver | None
    registered: tuple[OpenClProcessor, ...] = ()

    @property
    def is_device(self) -> bool:
        """Return whether a driver makes the processor a SYCL device."""
        return self.fetched is not None or bool(self.registered)

    def describe(self) -> str:
        """Return the driver in use, or that there is none."""
        if self.fetched is not None:
            version = read_toolchain_stamp(self.fetched.root).get("tag", "")
            return f"Intel's OpenCL driver {version} that setup fetched, in {self.fetched.root}"
        if self.registered:
            used = self.registered[0]
            driver = f"{used.driver} {used.version}".strip()
            return f"{driver}, installed on this machine, on {used.name}"
        return "no OpenCL driver runs on the processor, so it is no SYCL device"


def read_processor_driver_state(
        platform: str, home: DependencyHome | None,
        read_processors: Callable[[], tuple[OpenClProcessor, ...]]) -> ProcessorDriverState:
    """Return the drivers of this machine; its own are asked only when none was fetched.

    Args:
        home: The home whose roots are searched; the default home when ``None``.
        read_processors: Lists the processors the machine's OpenCL drivers report.
    """
    fetched = find_processor_driver(platform, home)
    return ProcessorDriverState(fetched, () if fetched is not None else read_processors())
