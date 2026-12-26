# registered_toolkits.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the toolkit of each GPU maker through the registered backends."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import final

from ..devices import MakerToolkit
from . import home
from .config import ProvisionConfig
from .dependency_home import DEFAULT_HOME, DependencyHome
from .gpu.registry import DEFAULT_REGISTRY, Registry


@final
class RegisteredToolkits:
    """The toolkits this machine has and lacks, read from the disk at each question.

    Args:
        cfg: The settings of the machine; its platform decides which makers need a toolkit.
        registry: The backends that are asked.
        dependency_home: The home a setup installs under.
    """

    def __init__(self, cfg: ProvisionConfig, registry: Registry = DEFAULT_REGISTRY, *,
                 dependency_home: DependencyHome = DEFAULT_HOME) -> None:
        """Store the settings, the backends and the home."""
        self._cfg = cfg
        self._registry = registry
        self._home = dependency_home

    def toolkit_of(self, maker: str, architectures: Sequence[str]) -> MakerToolkit | None:
        """Return what kernels for the GPUs of *maker* need, or None when the driver is enough."""
        spec = self._registry.for_probe_vendor(maker)
        offer = None if spec is None else spec.toolkit
        if offer is None or self._cfg.platform not in offer.platforms:
            return None
        fitting = spec.locator.locate_for(self._cfg, architectures)
        if fitting is not None:
            return MakerToolkit(offer.name, fitting.root, offer.cost, self._is_ours(fitting.root))
        other = spec.locator.locate(self._cfg)
        return MakerToolkit(offer.name, cost=offer.cost, unfit_folder=other and other.root)

    def _is_ours(self, folder: Path) -> bool:
        """Return whether *folder* is under the home of the Sushi programs."""
        return folder.absolute().is_relative_to(home.root(home=self._home))
