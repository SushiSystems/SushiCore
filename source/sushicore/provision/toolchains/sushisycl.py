# sushisycl.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Installs SushiSYCL from its release, with the clang and the NVIDIA tools it compiles through."""

from __future__ import annotations

import typing
from collections.abc import Mapping
from pathlib import Path

from ..dependency_home import DEFAULT_HOME, DependencyHome
from ..home import search_roots
from ..install_context import InstallContext
from ..install_location import ToolkitInstall
from ..licence_consent import Licence
from .building.sushi_sycl import package_root
from .driver_nvidia_tools import DriverNvidiaTools
from .driver_settings import (
    K_DRIVER_SETTINGS, DriverSettingsError, fill_driver_settings, read_driver_setting)
from .front_end_bundle import FrontEndBundle
from .nvidia_tools import K_MAKER, NvidiaTools, tools_root
from .nvidia_tools_provider import NvidiaToolsProvider
from .stamp import read_toolchain_stamp
from .sushisycl_package import SushiSyclPackage
from .sushisycl_parts import FrontEndProvider, PackageProvider
from .toolchain import OwnTools, ToolchainEnv
from .toolchain_search import ToolchainSearch

if typing.TYPE_CHECKING:
    from ..config import ProvisionConfig

__all__ = ["SUSHISYCL", "SushiSyclToolchain"]


@typing.final
class SushiSyclToolchain:
    """The company's own SYCL implementation, installed from the package of its release."""

    key = "sushisycl"
    pinned_on = ("windows", "linux")
    renews = True
    loads_adapters = False
    opencl_processor = False

    def __init__(self, *, home: DependencyHome = DEFAULT_HOME,
                 package: PackageProvider | None = None,
                 front_end: FrontEndProvider | None = None,
                 nvidia: NvidiaToolsProvider | None = None,
                 own_tools: Mapping[str, OwnTools] | None = None) -> None:
        """Bind the home :meth:`locate` reads; :meth:`install` reads the home of its context.

        Args:
            home: The home whose roots are searched; the deprecated default home when omitted.
            package: Provides SushiSYCL itself.
            front_end: Provides the clang++ that compiles the sources.
            nvidia: Provides the tools for NVIDIA GPUs.
            own_tools: Finds the tools a build compiles with, by maker; NVIDIA's when omitted.
        """
        self._home = home
        self.own_tools = own_tools or {K_MAKER: DriverNvidiaTools(home)}
        self._package = package or SushiSyclPackage()
        self._front_end = front_end or FrontEndBundle()
        self._nvidia = nvidia or NvidiaTools()

    def locate(self, cfg: ProvisionConfig) -> ToolkitInstall | None:
        """Return the configured or installed package, or None when there is none."""
        root = package_root(ToolchainSearch(cfg, search_roots(home=self._home)))
        if root is None:
            return None
        return ToolkitInstall(root=root, version=read_toolchain_stamp(root).get("tag"))

    def licences(self, ctx: InstallContext) -> list[Licence]:
        """Return NVIDIA's licence when *ctx* installs SushiSYCL with NVIDIA's tools, else none.

        Settings that cannot be read ask for none; :meth:`install` says what is wrong with them.
        """
        if not ctx.selection.includes(self.key) or not self._package.is_ours(ctx):
            return []
        try:
            return self._nvidia.licences(ctx) if self._takes_nvidia_tools(ctx) else []
        except (OSError, DriverSettingsError):
            return []

    def install(self, ctx: InstallContext, env: ToolchainEnv) -> bool:
        """Install the package, its clang++ and its NVIDIA tools, and record ``sushisycl_root``.

        A package a person named is recorded as it is.

        Returns:
            False when the package or a clang++ that is new enough is missing afterwards.
        """
        front_end = self._front_end.provide(ctx, env)
        root = self._package.provide(ctx, env.console)
        if front_end is None or root is None:
            return False
        ctx.resolved_paths["sushisycl_root"] = str(root)
        if not self._package.is_ours(ctx):
            return True
        try:
            self._complete(ctx, env, root, front_end)
        except (OSError, DriverSettingsError) as error:
            env.console.error(f"The settings of SushiSYCL were not written: {error}")
            return False
        return True

    def _complete(self, ctx: InstallContext, env: ToolchainEnv, root: Path,
                  front_end: Path) -> None:
        """Fetch NVIDIA's tools and name them and *front_end* in the package at *root*.

        Raises:
            DriverSettingsError: The settings of the package lack a setting or cannot hold a path.
            OSError: The settings could not be read or written.
        """
        paths = {"front_end": front_end}
        if self._takes_nvidia_tools(ctx):
            tools = self._nvidia.provide(ctx, env.console)
            if tools is not None:
                paths["nvidia_tools"] = tools
        if not ctx.dry_run:
            fill_driver_settings(root, paths)

    def _takes_nvidia_tools(self, ctx: InstallContext) -> bool:
        """Return whether the package leaves NVIDIA's tools to setup, as every release does.

        Raises:
            DriverSettingsError: The settings of the package lack a setting.
            OSError: The settings could not be read.
        """
        root = self._package.folder(ctx)
        if not (root / K_DRIVER_SETTINGS).is_file():
            return True
        named = read_driver_setting(root, "nvidia_tools")
        return not named or Path(named).resolve() == tools_root(ctx.home).resolve()


SUSHISYCL = SushiSyclToolchain()
