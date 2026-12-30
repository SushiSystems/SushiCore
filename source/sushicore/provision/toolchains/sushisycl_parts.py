# sushisycl_parts.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The contracts of the parts an installation of SushiSYCL is put together from."""

from __future__ import annotations

import typing
from pathlib import Path

from ..install_context import InstallContext
from ..provision_console import ProvisionConsole
from .toolchain import ToolchainEnv


@typing.runtime_checkable
class PackageProvider(typing.Protocol):
    """Provides the package of SushiSYCL's release."""

    def folder(self, ctx: InstallContext) -> Path:
        """Return the folder the provider writes to, installed or not."""
        ...

    def is_ours(self, ctx: InstallContext) -> bool:
        """Return whether the package of *ctx* is the provider's own, and not one a person named."""
        ...

    def provide(self, ctx: InstallContext, console: ProvisionConsole) -> Path | None:
        """Return the folder of the package, or None when there is none."""
        ...


@typing.runtime_checkable
class FrontEndProvider(typing.Protocol):
    """Provides the clang++ that compiles the sources."""

    def provide(self, ctx: InstallContext, env: ToolchainEnv) -> Path | None:
        """Return the compiler, or None when there is none that is new enough."""
        ...
