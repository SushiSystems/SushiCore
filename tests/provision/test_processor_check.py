# test_processor_check.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the doctor row of the processor."""

from __future__ import annotations

import pytest

from sushicore.provision.check_state import State
from sushicore.provision.dependency_home import DependencyHome
from sushicore.provision.fragments import Dependency
from sushicore.provision.fragments_memory import InMemoryDependencySource
from sushicore.provision.processor_check import processor_check

from .processor_fakes import K_RYZEN, WheelIndex

pytestmark = pytest.mark.medium


def test_a_toolchain_that_needs_no_driver_leaves_the_row_ok(tmp_path):
    """Check that a machine on SushiSYCL is not told to fetch a driver its programs never load."""
    source = InMemoryDependencySource([*WheelIndex().source().all(), Dependency(
        name="sushisycl", provides="sycl-toolchain", owner="sushiruntime")])
    result = processor_check(source, "windows", DependencyHome(lambda: tmp_path), "sr setup",
                             lambda: (), "sushisycl").run()
    assert (result.state, result.fix) == (State.OK, "")


@pytest.mark.parametrize(("source", "processors", "state", "said", "fix"), [
    (WheelIndex().source(), (K_RYZEN,), State.OK, "Intel(R) OpenCL 2026.21", ""),
    (WheelIndex().source(), (), State.WARN, "it is no SYCL device", "sr setup"),
    (InMemoryDependencySource([]), (), State.OK, "no module declares a driver", ""),
], ids=["a driver", "none", "not declared"])
def test_the_row_names_the_driver_or_the_command_that_fetches_one(
        tmp_path, source, processors, state, said, fix):
    """Warns and never fails, since a GPU runs kernels without the processor."""
    check = processor_check(source, "windows", DependencyHome(lambda: tmp_path), "sr setup",
                            lambda: processors)
    result = check.run()
    assert (result.state, result.fix, check.required) == (state, fix, False)
    assert said in result.detail
