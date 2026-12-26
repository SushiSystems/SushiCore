# device_toolkits.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Declares the port that tells what the GPUs of each maker need."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from .maker_toolkit import MakerToolkit


class DeviceToolkits(Protocol):
    """Knows the toolkit kernels are compiled with, for each maker."""

    def toolkit_of(self, maker: str, architectures: Sequence[str]) -> MakerToolkit | None:
        """Return what kernels for the GPUs of *maker* need, or None when the driver is enough.

        Args:
            architectures: What the kernels are compiled for, such as ``sm_86``; empty means every
                GPU of the maker the driver reports.
        """
        ...
