# test_processor_devices.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests listing the processor."""

from __future__ import annotations

import pytest

from sushicore.devices import DeviceKind, MachineDevice
from sushicore.provision.processor_devices import ProcessorDevices

pytestmark = pytest.mark.small


def test_the_processor_is_one_device_without_a_maker():
    """Lets the word `amd` mean the GPUs of a machine and never its Ryzen."""
    assert ProcessorDevices(lambda: "AMD Ryzen 5 7600X").devices() == (
        MachineDevice(DeviceKind.PROCESSOR, "AMD Ryzen 5 7600X"),)
