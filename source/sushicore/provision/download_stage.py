# download_stage.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The contract of a download that no package manager and no toolchain brings."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from .install_context import InstallContext
from .inventory_row import InventoryRow
from .licence_consent import Licence


@runtime_checkable
class DownloadStage(Protocol):
    """One download of an install run, for a module whose fragments pin it.

    Attributes:
        reads_devices: Whether the stage needs the devices of the machine to know if it is due.
    """

    reads_devices: bool

    def rows(self, ctx: InstallContext) -> list[InventoryRow]:
        """Return the inventory rows of the download; none when no fragment pins it."""
        ...

    def licences(self, ctx: InstallContext) -> list[Licence]:
        """Return the licences the download needs for *ctx*; none when it is not due."""
        ...

    def provision(self, ctx: InstallContext) -> None:
        """Download what is due; a failure warns and the run goes on."""
        ...
