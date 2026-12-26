# test_device_level.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the order of the levels."""

from __future__ import annotations

import pytest

from sushicore.devices import DeviceLevel

pytestmark = pytest.mark.small


@pytest.mark.parametrize(("level", "included"), [
    ("off", ["off"]), ("build", ["off", "build"]), ("use", ["off", "build", "use"]),
    ("share", ["off", "build", "use", "share"]),
])
def test_a_level_includes_those_before_it(level, included):
    """Compares each level with all four."""
    assert [other.value for other in DeviceLevel if DeviceLevel(level).includes(other)] == included
