# test_device_choice.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests finding the choice of a device."""

from __future__ import annotations

from dataclasses import replace

import pytest

from sushicore.devices import ChosenDevice, DeviceChoice, DeviceLevel

from .sample_devices import GEFORCE, RADEON

pytestmark = pytest.mark.small


def test_the_choice_of_a_device_follows_it_to_another_slot():
    """Finds a device by its id, and nothing for a device without a choice."""
    chosen = ChosenDevice(GEFORCE, DeviceLevel.OFF)
    choice = DeviceChoice((chosen,))
    assert choice.of(replace(GEFORCE, pci="0000:09:00.0")) is chosen
    assert choice.of(RADEON) is None
