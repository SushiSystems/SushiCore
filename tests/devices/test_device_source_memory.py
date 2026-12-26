# test_device_source_memory.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the source that lists fixed devices."""

from __future__ import annotations

import pytest

from sushicore.devices.device_source_memory import InMemoryDeviceSource

from .sample_devices import RADEON

pytestmark = pytest.mark.small


def test_the_source_counts_its_readers():
    """Lists the devices it was given, and says how often."""
    source = InMemoryDeviceSource(RADEON)
    assert (source.devices(), source.devices(), source.asked) == ((RADEON,), (RADEON,), 2)
