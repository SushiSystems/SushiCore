# test_toolchain_status.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that the status rows and the active compiler follow the table and the chosen toolchain."""

from __future__ import annotations

import pytest

from sushicore.provision.check_state import State
from sushicore.provision.checks import chosen_toolchain_check
from sushicore.provision.config import ProvisionSettings
from sushicore.provision.dependency_home import DependencyHome
from sushicore.provision.fragments import Dependency
from sushicore.provision.fragments_memory import InMemoryDependencySource
from sushicore.provision.toolchain_status import (
    active_sycl_compiler, toolchain_presence, toolchain_status)
from sushicore.provision.toolchains.registry import ToolchainRegistry

from .toolchains.invented_toolchain import invented_row

pytestmark = pytest.mark.small

K_HOME = DependencyHome(lambda: "C:/nowhere")
K_SOURCE = InMemoryDependencySource(
    [Dependency(name="invented", provides="sycl-toolchain", owner="sushiruntime")])


def _registry(**changes) -> ToolchainRegistry:
    """Return a table of a first toolchain and the invented one."""
    return ToolchainRegistry((invented_row("first"), invented_row("invented", **changes)))


@pytest.mark.parametrize(("program", "state"), [("C:/x/c++", State.OK), ("", State.FAIL)])
def test_doctor_reads_its_status(program, state):
    """Check that the status row and the check of the chosen toolchain follow the row's class."""
    registry = _registry(program=program)
    rows = toolchain_status(ProvisionSettings(platform="linux"), False, home=K_HOME,
                            registry=registry, runs=lambda _path: True)
    present = {name: found for name, found, _text in rows}
    assert present == {"first": False, "invented": bool(program)}
    check = chosen_toolchain_check(K_SOURCE, present, "invented", "sx", registry)
    assert check.run().state is state


def test_a_compiler_that_does_not_start_is_not_present():
    """Check that a file at the right path is not enough."""
    registry = _registry(program="C:/x/c++")
    rows = toolchain_status(ProvisionSettings(platform="linux"), False, home=K_HOME,
                            registry=registry, runs=lambda _path: False)
    assert [found for _name, found, _text in rows] == [False, False]


def test_the_presence_holds_one_answer_per_row():
    """Check that setup reads every toolchain of the table."""
    presence = toolchain_presence(ProvisionSettings(platform="linux"), home=K_HOME,
                                  registry=_registry())
    assert presence == {"first": False, "invented": False}


def test_the_chosen_toolchain_is_the_active_compiler_before_the_others():
    """Check that the settings decide, and that a compiler which does not start is passed over."""
    registry = ToolchainRegistry((invented_row("first", program="/first"),
                                  invented_row("invented", program="/invented")))
    cfg = ProvisionSettings(platform="linux", toolchain="invented")

    def active(working: set[str]) -> tuple[str | None, str]:
        return active_sycl_compiler(cfg, home=K_HOME, registry=registry,
                                    runs=lambda path: path in working)

    assert active({"/first", "/invented"}) == ("invented", "/invented")
    assert active({"/first"}) == ("first", "/first")
    assert active(set()) == (None, "")
