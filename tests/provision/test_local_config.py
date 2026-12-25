# test_local_config.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which paths setup writes into the settings of a module."""

from __future__ import annotations

import pytest

from sushicore.provision.config import ProvisionSettings
from sushicore.provision.dependency_home import DependencyHome
from sushicore.provision.local_config import resolve_local_config
from sushicore.provision.toolchains.registry import ToolchainRegistry

from .toolchains.invented_toolchain import invented_row

K_REGISTRY = ToolchainRegistry((invented_row("first", program="/first/c++"),
                                invented_row("second")))


@pytest.mark.medium
def test_the_settings_of_each_installed_toolchain_are_written(tmp_path):
    """Check that a toolchain that is absent leaves no empty path."""
    values = resolve_local_config(ProvisionSettings(platform="linux"),
                                  home=DependencyHome(lambda: tmp_path), registry=K_REGISTRY)
    assert values == {"invented_exe": "/first/c++"}
