# test_processor_driver_state.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests saying which driver runs on the processor."""

from __future__ import annotations

import pytest

from sushicore.provision.dependency_home import DependencyHome
from sushicore.provision.processor_driver_state import read_processor_driver_state

from .processor_fakes import K_RYZEN, unpacked

pytestmark = pytest.mark.medium


@pytest.mark.parametrize(("processors", "is_device", "said"), [
    ((K_RYZEN,), True, "Intel(R) OpenCL 2026.21, installed on this machine, on AMD Ryzen 5 7600X"),
    ((), False, "no OpenCL driver runs on the processor, so it is no SYCL device"),
], ids=["a driver of the machine", "none"])
def test_a_machine_without_a_fetched_driver_is_asked_for_its_own(
        tmp_path, processors, is_device, said):
    """Names the first driver, which is the one a loader lists first."""
    state = read_processor_driver_state("windows", DependencyHome(lambda: tmp_path),
                                        lambda: processors)
    assert (state.is_device, state.describe()) == (is_device, said)


def test_a_fetched_driver_is_the_one_in_use(tmp_path):
    """Does not ask the drivers of the machine then."""
    root = unpacked(tmp_path, "intelocl64.dll", "tbb12.dll")
    asked = []
    state = read_processor_driver_state("windows", DependencyHome(lambda: tmp_path),
                                        lambda: asked.append(1) or ())
    assert state.is_device
    assert state.describe() == f"Intel's OpenCL driver 2026.3.0 that setup fetched, in {root}"
    assert asked == []
