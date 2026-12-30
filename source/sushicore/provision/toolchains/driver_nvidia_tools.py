# driver_nvidia_tools.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the NVIDIA tools sushisycl++ compiles with."""

from __future__ import annotations

import os
import typing
from collections.abc import Mapping
from pathlib import Path

from ...devices import MakerToolkit
from ..dependency_home import DependencyHome
from ..home import search_roots
from ..target import target_of
from .building.sushi_sycl import package_root
from .driver_settings import DriverSettingsError, read_driver_setting
from .nvidia_tools import K_COST, tools_root
from .toolchain_search import ToolchainSearch

if typing.TYPE_CHECKING:
    from ..config import ProvisionConfig

#: The variable the driver reads before its settings.
K_VARIABLE = "SY_NVIDIA_TOOLS"

#: The name of the tools in a sentence.
K_NAME = "NVIDIA's ptxas and libdevice"


@typing.final
class DriverNvidiaTools:
    """Reads the folder of the tools where the driver does: its variable, then its settings.

    Args:
        home: The home whose roots are searched for SushiSYCL.
        environ: The variables of the process; :data:`os.environ` when None.
    """

    def __init__(self, home: DependencyHome, environ: Mapping[str, str] | None = None) -> None:
        """Store the home and the variables."""
        self._home = home
        self._environ = os.environ if environ is None else environ

    def locate(self, cfg: ProvisionConfig) -> MakerToolkit:
        """Return the tools, with a folder only when that holds ``ptxas`` for the platform."""
        folder = self._folder(cfg)
        if folder is None or not (folder / "bin" / target_of(cfg).ptxas_executable).is_file():
            return MakerToolkit(K_NAME, cost=K_COST)
        return MakerToolkit(K_NAME, folder, K_COST, folder == tools_root(self._home))

    def _folder(self, cfg: ProvisionConfig) -> Path | None:
        """Return the folder that is named, or setup's own while there is no package to name one."""
        named = self._environ.get(K_VARIABLE, "")
        if not named:
            root = package_root(ToolchainSearch(cfg, search_roots(home=self._home)))
            if root is None:
                return tools_root(self._home)
            try:
                named = read_driver_setting(root, "nvidia_tools")
            except (OSError, DriverSettingsError):
                return None
        return Path(named) if named else None
