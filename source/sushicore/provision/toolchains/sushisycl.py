# sushisycl.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds an installed SushiSYCL for setup, which cannot download one while no release exists."""

from __future__ import annotations

import typing

from ..dependency_home import DEFAULT_HOME, DependencyHome
from ..home import search_roots
from ..install_context import InstallContext
from ..install_location import ToolkitInstall
from ..licence_consent import Licence
from .building.sushi_sycl import package_root
from .toolchain import ToolchainEnv
from .toolchain_search import ToolchainSearch

if typing.TYPE_CHECKING:
    from ..config import ProvisionConfig

__all__ = ["SUSHISYCL", "SushiSyclToolchain"]


@typing.final
class SushiSyclToolchain:
    """The company's own SYCL implementation, installed by its own CLI."""

    key = "sushisycl"
    pinned_on: tuple[str, ...] = ()

    def __init__(self, *, home: DependencyHome = DEFAULT_HOME) -> None:
        """Bind the home :meth:`locate` reads; :meth:`install` reads the home of its context.

        Args:
            home: The home whose roots are searched; the deprecated default home when omitted.
        """
        self._home = home

    def locate(self, cfg: ProvisionConfig) -> ToolkitInstall | None:
        """Return the configured or installed package, or None when there is none."""
        return self._locate(cfg, self._home)

    def licences(self, ctx: InstallContext) -> list[Licence]:
        """Return no licence: nothing is downloaded."""
        return []

    def install(self, ctx: InstallContext, env: ToolchainEnv) -> bool:
        """Record ``sushisycl_root`` of an installed package, or say how to name one.

        Returns:
            False when no package is found, since this run cannot install one.
        """
        found = self._locate(ctx.cfg, ctx.home)
        if found is not None:
            ctx.resolved_paths["sushisycl_root"] = str(found.root)
            env.console.info(f"SushiSYCL already present: {found.root}")
            return True
        env.console.error(
            "SushiSYCL has no published package yet, so setup cannot install it. Build one in its "
            "checkout with `sy package` and name its folder as sushisycl_root in "
            "cli/config.local.toml.")
        return False

    @staticmethod
    def _locate(cfg: ProvisionConfig, home: DependencyHome) -> ToolkitInstall | None:
        """Return the package the settings name or a root of *home* holds, or None."""
        root = package_root(ToolchainSearch(cfg, search_roots(home=home)))
        return None if root is None else ToolkitInstall(root=root, version=None)


SUSHISYCL = SushiSyclToolchain()
