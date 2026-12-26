# test_every_device_rule.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the rule that leaves no device out."""

from __future__ import annotations

import pytest

from sushicore.devices import DeviceLevel, EveryDeviceRule

from .sample_devices import DESK, RADEON

pytestmark = pytest.mark.small


def test_every_device_is_on():
    """Turns on the GPU in the processor too, and keeps the order of the devices."""
    selection = EveryDeviceRule().select(DESK)
    assert selection.at_least(DeviceLevel.SHARE) == DESK
    assert selection.main() is RADEON
