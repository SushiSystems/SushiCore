# test_device_picker_memory.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the picker that answers what it was given."""

from __future__ import annotations

import pytest

from sushicore.device_picker_memory import InMemoryDevicePicker
from sushicore.devices import DeviceChoice

from tests.devices.sample_devices import DESK

pytestmark = pytest.mark.small


def test_the_picker_keeps_what_it_was_asked_with():
    """Answers its choice, and shows a test the devices and the old choice."""
    answer = DeviceChoice()
    picker = InMemoryDevicePicker(answer)
    assert picker.pick(DESK, DeviceChoice()) is answer
    assert picker.asked == [(DESK, DeviceChoice())]
