# test_device_toolkits_memory.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the toolkits that are fixed for a test."""

import pytest

from sushicore.devices import MakerToolkit
from sushicore.devices.device_toolkits_memory import InMemoryDeviceToolkits

pytestmark = pytest.mark.small


def test_the_toolkit_of_a_maker_is_the_one_that_was_given():
    """Keeps the makers apart."""
    rocm = MakerToolkit("ROCm")
    toolkits = InMemoryDeviceToolkits(amd=rocm)
    assert (toolkits.toolkit_of("amd", ()), toolkits.toolkit_of("nvidia", ())) == (rocm, None)
