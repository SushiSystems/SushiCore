# nvidia_tools_stage.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The NVIDIA part of an install run, for a module that compiles SushiSYCL's kernels itself."""

from __future__ import annotations

import functools
from pathlib import Path
from typing import final

from .fragments import SHARED_OWNER, IDependencySource
from .install_context import InstallContext
from .inventory_row import K_MISSING, K_NOT_NEEDED, K_OK, InventoryRow
from .licence_consent import Licence
from .provision_console import ProvisionConsole
from .toolchains.nvidia_tools import (
    K_COMPILER_ENTRY, K_COST, K_HEADER_ENTRY, K_MAKER, NvidiaTools, tools_root)
from .toolchains.nvidia_tools_provider import NvidiaToolsProvider, named_nvidia_tools


@final
class NvidiaToolsStage:
    """Fetches ptxas, libdevice and cuda.h for a module whose own fragment pins them.

    A module on the ``sushisycl`` toolchain gets them from the toolchain's installer. A folder
    the module's setting ``nvidia_tools`` names stands in for the download.

    Args:
        source: The fragments of the run.
        console: The console the stage prints through.
        tools: Finds and downloads the files.
    """

    def __init__(self, source: IDependencySource, console: ProvisionConsole,
                 tools: NvidiaToolsProvider | None = None) -> None:
        """Store the collaborators; the fragments are not read yet."""
        self._source = source
        self._console = console
        self._tools = tools or NvidiaTools()

    @property
    def reads_devices(self) -> bool:
        """Return whether a module of the run pins the files, which are due with a GPU of NVIDIA."""
        return bool(self._owner)

    def rows(self, ctx: InstallContext) -> list[InventoryRow]:
        """Return one row per pinned archive; none when the module pins them not."""
        if not self._owner:
            return []
        status, detail = self._state(ctx)
        return [(entry, status, self._owner, detail) for entry in (K_COMPILER_ENTRY, K_HEADER_ENTRY)]

    def licences(self, ctx: InstallContext) -> list[Licence]:
        """Return NVIDIA's licence when the files are downloaded for *ctx*, else none."""
        return self._tools.licences(ctx) if self._is_open(ctx) else []

    def provision(self, ctx: InstallContext) -> None:
        """Download the files when they are missing or outdated."""
        if self._is_open(ctx):
            self._tools.provide(ctx, self._console)

    @functools.cached_property
    def _owner(self) -> str:
        """Return the module whose fragment pins the files, or '' when only the shared one does."""
        return next((dep.owner for dep in self._source.all()
                     if dep.name == K_COMPILER_ENTRY and dep.owner != SHARED_OWNER), "")

    def _is_open(self, ctx: InstallContext) -> bool:
        """Return whether the module pins the files and no setting names others."""
        return bool(self._owner) and not self._named(ctx)

    @staticmethod
    def _named(ctx: InstallContext) -> str:
        """Return the folder the module's settings name, or '' when it is setup's own or none."""
        named = named_nvidia_tools(ctx.cfg)
        if not named or Path(ctx.cfg.expand(named)).resolve() == tools_root(ctx.home).resolve():
            return ""
        return named

    def _state(self, ctx: InstallContext) -> tuple[str, str]:
        """Return the status of the files on the machine of *ctx*, and what it rests on."""
        named = self._named(ctx)
        if named:
            return K_OK, f"nvidia_tools names {named}"
        if K_MAKER not in ctx.devices.makers():
            return K_NOT_NEEDED, "no NVIDIA GPU to compile for"
        if self._tools.licences(ctx):
            return K_MISSING, K_COST
        return K_OK, str(tools_root(ctx.home))
