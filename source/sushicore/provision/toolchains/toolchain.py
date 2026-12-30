# toolchain.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The SYCL toolchain contract: what an installer answers, what a run hands it."""

from __future__ import annotations

import dataclasses
import typing
from collections.abc import Mapping
from typing import Any, Callable

from ...devices import MakerToolkit
from ..install_location import ToolkitFinder
from ..licence_consent import Licence
from ..packages import IPackageManager, LinuxPackageManager
from ..install_context import InstallContext

if typing.TYPE_CHECKING:
    from ..config import ProvisionConfig


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class ToolchainEnv:
    """What one install run hands every toolchain installer.

    Args:
        console: The console the installer prints through.
        managers: The package managers this run installs through.
        mgr: The Linux distro package manager; None on a target without one.
        vcpkg: The vcpkg manager, or None when unavailable.
        install_oneapi: Runs the oneAPI offline installer for a run and reports success.
    """

    console: Any
    managers: list[IPackageManager]
    mgr: LinuxPackageManager | None
    vcpkg: IPackageManager | None
    install_oneapi: Callable[[InstallContext], bool]


class OwnTools(typing.Protocol):
    """Finds the tools a toolchain brings to compile for the GPUs of one maker."""

    def locate(self, cfg: ProvisionConfig) -> MakerToolkit:
        """Return the tools, without a folder while they are not installed."""
        ...


@typing.runtime_checkable
class Toolchain(ToolkitFinder, typing.Protocol):
    """Finds one SYCL toolchain, names its licences and installs it.

    Attributes:
        key: The toolchain's own name, e.g. ``"intel-llvm"``.
        pinned_on: The platforms whose install downloads a file a fragment pins under ``key``.
        own_tools: The tools its install brings, by the maker whose GPUs it compiles for with them,
            so that the toolkit of that maker is not needed.
        renews: Whether an install on a machine that has it brings it to the pinned version, so that
            every setup of a module that builds with it runs the install.
        loads_adapters: Whether its programs reach a GPU through DPC++'s adapters, which a run
            then builds.
        opencl_processor: Whether its programs reach the processor through an OpenCL driver, which a
            run then fetches where the machine has none.
    """

    key: str
    pinned_on: tuple[str, ...]
    own_tools: Mapping[str, OwnTools]
    renews: bool
    loads_adapters: bool
    opencl_processor: bool

    def licences(self, ctx: InstallContext) -> list[Licence]:
        """Return the licences installing this toolchain needs for *ctx*; empty when none."""
        ...

    def install(self, ctx: InstallContext, env: ToolchainEnv) -> bool:
        """Install the toolchain and record its paths in *ctx*. Return False on a fatal failure."""
        ...
