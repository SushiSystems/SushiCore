# test_new_row.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that a toolchain added as one row reaches every part of provisioning."""

from __future__ import annotations

import pytest

from sushicore.console_memory import RecordingConsole
from sushicore.provision.check_state import State
from sushicore.provision.checks import digest_check
from sushicore.provision.config import ProvisionSettings
from sushicore.provision.fragments import Dependency
from sushicore.provision.fragments_memory import InMemoryDependencySource
from sushicore.provision.gpu_stage import GpuStage
from sushicore.provision.install_context import InstallContext
from sushicore.provision.install_deps_plan import InstallServices
from sushicore.provision.machine_actions import MachineActions
from sushicore.provision.selection import components, derive, enabled_keys
from sushicore.provision.toolchain_install import install_toolchains
from sushicore.provision.toolchain_selection import ToolchainSelection
from sushicore.provision.toolchains.registry import ToolchainRegistry

from ..invented_toolchain import invented_row

pytestmark = pytest.mark.small

K_SOURCE = InMemoryDependencySource(
    [Dependency(name="invented", provides="sycl-toolchain", owner="sushiruntime")])


def _registry(**changes) -> ToolchainRegistry:
    """Return a table of a first toolchain and the invented one."""
    return ToolchainRegistry((invented_row("first"), invented_row("invented", **changes)))


def test_setup_selects_and_offers_it():
    """Check the components and the default choice of a module that declares it."""
    registry = _registry()
    chosen = derive(K_SOURCE, present={}, registry=registry)
    assert enabled_keys(chosen, registry) == ["invented"]
    assert [component.key for component in components(registry)] == ["first", "invented", "gpu"]


def test_setup_installs_it():
    """Check that a selected row is installed and one that is not selected is left."""
    log: list[str] = []
    registry = ToolchainRegistry((invented_row("first", log=log),
                                  invented_row("invented", log=log, result=False)))
    console = RecordingConsole()
    actions = MachineActions(refresh_path=lambda: None)
    services = InstallServices(source=K_SOURCE, managers=[], console=console, actions=actions,
                               gpu=GpuStage(console=console, actions=actions))
    ctx = InstallContext(cfg=ProvisionSettings(platform="linux"),
                         selection=ToolchainSelection(frozenset({"invented"})))

    ok = install_toolchains(ctx, services, mgr=None, vcpkg=None, registry=registry)

    assert (log, ok) == (["invented"], False)


def test_the_download_pins_ask_for_its_digest():
    """Check that a pinned download of the row is missed when the fragment gives no digest."""
    result = digest_check(K_SOURCE, "linux", _registry()).run()
    assert result.state is State.WARN
    assert "invented" in result.detail
