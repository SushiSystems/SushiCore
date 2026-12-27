# processor_driver_layout.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Declares what differs by platform in an unpacked OpenCL driver of the processor."""

from __future__ import annotations

import typing
from dataclasses import dataclass
from pathlib import Path

from .gpu.toolkit_environment import ToolkitEnvironment


@typing.final
@dataclass(frozen=True, slots=True)
class ProcessorDriver:
    """An unpacked OpenCL driver of the processor.

    Args:
        root: The folder ``setup`` unpacked it into.
        library: The driver an OpenCL loader opens.
        threading_library: The oneTBB library the driver runs its work on.
    """

    root: Path
    library: Path
    threading_library: Path

    def folders(self) -> tuple[str, ...]:
        """Return the folders of the libraries, each once."""
        return tuple(dict.fromkeys(
            str(path.parent) for path in (self.library, self.threading_library)))


class IProcessorDriverLayout(typing.Protocol):
    """Knows the files of the driver on one platform and how a loader is pointed at them.

    Attributes:
        library: The file name of the driver.
        threading_library: The file name of the oneTBB library it needs.
        megabytes: What the packages of the driver weigh together.
    """

    library: str
    threading_library: str
    megabytes: int

    def configure(self, driver: ProcessorDriver) -> None:
        """Write the files below the root of *driver* that let it load; raises ``OSError``."""
        ...

    def environment(self, driver: ProcessorDriver) -> ToolkitEnvironment:
        """Return what a program needs in its environment to find *driver*."""
        ...
