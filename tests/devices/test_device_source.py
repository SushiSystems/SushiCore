# test_device_source.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests joining the sources of devices."""

from __future__ import annotations

import pytest

from sushicore.devices import EverySource, FirstSource
from sushicore.devices.device_source_memory import InMemoryDeviceSource

from .sample_devices import GEFORCE, PROCESSOR, RADEON

pytestmark = pytest.mark.small


def test_every_source_is_listed_in_order():
    """Joins three sources, one of them empty."""
    source = EverySource((InMemoryDeviceSource(RADEON), InMemoryDeviceSource(),
                          InMemoryDeviceSource(GEFORCE, PROCESSOR)))
    assert source.devices() == (RADEON, GEFORCE, PROCESSOR)


def test_the_first_source_that_answers_is_enough():
    """Asks no further once a source listed a device."""
    late = InMemoryDeviceSource(PROCESSOR)
    source = FirstSource((InMemoryDeviceSource(), InMemoryDeviceSource(RADEON), late))
    assert source.devices() == (RADEON,)
    assert late.asked == 0
    assert FirstSource((InMemoryDeviceSource(),)).devices() == ()
