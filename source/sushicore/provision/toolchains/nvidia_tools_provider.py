# nvidia_tools_provider.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The contract of what fetches NVIDIA's compiler tools, and of settings that name them."""

from __future__ import annotations

import typing
from pathlib import Path

from ..install_context import InstallContext
from ..licence_consent import Licence
from ..provision_console import ProvisionConsole


@typing.runtime_checkable
class NvidiaToolsProvider(typing.Protocol):
    """Provides ptxas, libdevice and ``cuda.h`` to a run that compiles for an NVIDIA GPU."""

    def licences(self, ctx: InstallContext) -> list[Licence]:
        """Return the licences the download for *ctx* needs; empty when nothing is downloaded."""
        ...

    def provide(self, ctx: InstallContext, console: ProvisionConsole) -> Path | None:
        """Return the folder of the files, or None when there is none."""
        ...


@typing.runtime_checkable
class NamesNvidiaTools(typing.Protocol):
    """Settings of a module that compiles through the files and can name a folder of them.

    Attributes:
        nvidia_tools: The folder; empty for the one setup fetches.
    """

    nvidia_tools: str


def named_nvidia_tools(settings: object) -> str:
    """Return the folder *settings* name, or '' when they name none or cannot."""
    return settings.nvidia_tools if isinstance(settings, NamesNvidiaTools) else ""
