# toolchain_selection.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Which SYCL toolchains, and whether the GPU toolkit, a run provisions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final


@final
@dataclass(frozen=True)
class ToolchainSelection:
    """What a run provisions beside the declared dependencies.

    Args:
        toolchains: The names of the SYCL toolchains to install.
        gpu: Whether the detected GPU's toolkit is installed.
        own_tools: The makers whose toolkit is left out, because every toolchain of the module
            brings its own tools for their GPUs.
        adapters: Whether DPC++'s GPU adapters are built.
        opencl_processor: Whether the processor needs an OpenCL driver to be a SYCL device.
    """

    toolchains: frozenset[str] = frozenset()
    gpu: bool = False
    own_tools: frozenset[str] = frozenset()
    adapters: bool = True
    opencl_processor: bool = True

    def includes(self, name: str) -> bool:
        """Return whether the SYCL toolchain *name* is installed."""
        return name in self.toolchains
