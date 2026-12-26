# test_device_toolkits.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that the real and the in-memory toolkits both answer the port."""

from pathlib import Path

import pytest

from sushicore.devices import MakerToolkit
from sushicore.devices.device_toolkits import DeviceToolkits
from sushicore.devices.device_toolkits_memory import InMemoryDeviceToolkits
from sushicore.provision.config import ProvisionSettings
from sushicore.provision.gpu.registry import Registry
from sushicore.provision.registered_toolkits import RegisteredToolkits

pytestmark = pytest.mark.small


@pytest.mark.parametrize("toolkits", [
    InMemoryDeviceToolkits(amd=MakerToolkit("ROCm", Path("rocm"))),
    RegisteredToolkits(ProvisionSettings(platform="linux"), Registry(())),
], ids=["in memory", "registered"])
def test_a_maker_nobody_knows_needs_no_toolkit(toolkits: DeviceToolkits):
    """Asks each implementation for a maker it was told nothing about."""
    assert toolkits.toolkit_of("nobody", ()) is None
