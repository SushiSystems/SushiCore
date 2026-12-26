# test_named_rule.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests a run that names its devices."""

from __future__ import annotations

import pytest

from sushicore.devices import DeviceLevel, NamedRule, TargetArchitecture, UnknownDeviceError

from .sample_devices import DESK, GEFORCE, PROCESSOR, PROCESSOR_GPU, RADEON

pytestmark = pytest.mark.small


def test_the_first_word_names_the_main_device():
    """Puts a smaller card first when the run does."""
    selection = NamedRule(["3080", "9060"]).select(DESK)
    assert selection.main() is GEFORCE
    assert selection.at_least(DeviceLevel.USE) == (GEFORCE, RADEON)


def test_a_word_for_several_devices_turns_each_on():
    """Takes both GPUs of one maker, the card as the main one."""
    selection = NamedRule(["amd"]).select(DESK)
    assert selection.at_least(DeviceLevel.SHARE) == (RADEON, PROCESSOR_GPU)
    assert selection.main() is RADEON


def test_an_architecture_no_device_has_is_only_compiled_for():
    """Keeps the main device the first one that is here."""
    selection = NamedRule(["gfx1103", "cpu"]).select(DESK)
    assert selection.targets == (TargetArchitecture("amd", "gfx1103"),)
    assert selection.main() is PROCESSOR


def test_an_architecture_of_the_machine_is_its_device():
    """Turns the device on, and adds no second target."""
    selection = NamedRule(["gfx1200"]).select(DESK)
    assert selection.main() is RADEON
    assert selection.targets == ()


def test_an_unknown_word_stops_the_run():
    """Refuses the whole list for one wrong word."""
    with pytest.raises(UnknownDeviceError, match="4090"):
        NamedRule(["3080", "4090"]).select(DESK)
