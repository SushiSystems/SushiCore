# local_config.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Collects the machine-specific tool paths that ``setup`` writes to a config file."""

from __future__ import annotations

from .config import ProvisionConfig
from .dependency_home import DependencyHome
from .home import search_roots
from .probe_plan import PROBE_PLANS
from .target import target_of
from .toolchains.registry import DEFAULT_REGISTRY, ToolchainRegistry
from .toolchains.toolchain_search import ToolchainSearch


def resolve_local_config(cfg: ProvisionConfig, gpu: bool = False, *,
                         home: DependencyHome | None = None,
                         registry: ToolchainRegistry = DEFAULT_REGISTRY) -> dict[str, str]:
    """Probe machine-specific tool paths to write into ``[tool.<platform>]``.

    Returns only the fields that were found, so no empty placeholder hides a committed default.

    Args:
        home: The home whose roots are searched; the default home when ``None``.
        registry: The toolchains whose paths are written when they are installed.
    """
    values = PROBE_PLANS.plan_for(target_of(cfg), home=home).resolve_local_config(cfg)
    search = ToolchainSearch(cfg, search_roots(home=home))
    for row in registry.rows():
        for field, value in row.building.settings(search).items():
            values.setdefault(field, value)
    return values
