# test_chosen_rule.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests a choice over the automatic rule."""

from __future__ import annotations

import pytest

from sushicore.devices import ChosenDevice, ChosenRule, DeviceChoice, DeviceLevel

from .sample_devices import DESK, GEFORCE, RADEON

pytestmark = pytest.mark.small


def test_a_selection_says_which_levels_a_person_chose():
    """Marks the chosen device, and not one that is only the main device."""
    choice = DeviceChoice((ChosenDevice(GEFORCE, None, True), ChosenDevice(RADEON, DeviceLevel.USE)))
    selected = ChosenRule(choice).select(DESK).devices
    assert [s.device for s in selected if s.is_chosen] == [RADEON]
    assert [s.device for s in selected if s.is_main] == [GEFORCE]
