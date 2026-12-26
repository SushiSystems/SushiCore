# test_choice_editor.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests changing a choice by name."""

from __future__ import annotations

from dataclasses import replace

import pytest

from sushicore.devices import (
    AmbiguousDeviceError, ChosenDevice, ChosenRule, DeviceChoice, DeviceLevel, DevicesError,
    TargetArchitecture, UnknownDeviceError,
)
from sushicore.devices.choice_editor import ChoiceEditor

from .sample_devices import DESK, GEFORCE, GEFORCE_TI, PROCESSOR_GPU, RADEON

pytestmark = pytest.mark.small

K_EDITOR = ChoiceEditor(DESK)
K_NOTHING = DeviceChoice()
K_GFX1103 = TargetArchitecture("amd", "gfx1103")


def test_a_level_goes_to_every_device_the_name_fits():
    """Changes both GPUs of a maker and leaves the others without a choice."""
    assert K_EDITOR.level_named(K_NOTHING, "amd", DeviceLevel.USE).devices == (
        ChosenDevice(RADEON, DeviceLevel.USE), ChosenDevice(PROCESSOR_GPU, DeviceLevel.USE))


def test_a_second_level_replaces_the_first():
    """Keeps one record for a device, with what its driver says now."""
    old = DeviceChoice((ChosenDevice(replace(RADEON, memory_bytes=1), DeviceLevel.OFF),))
    assert K_EDITOR.level_named(old, "9060", DeviceLevel.SHARE).devices == (
        ChosenDevice(RADEON, DeviceLevel.SHARE),)


def test_a_main_device_that_stops_computing_gives_the_role_up():
    """Keeps the role at `use`, and drops it at `build`."""
    main = K_EDITOR.main_named(K_NOTHING, "3080")
    assert K_EDITOR.level_named(main, "3080", DeviceLevel.USE).devices[0].is_main
    assert not K_EDITOR.level_named(main, "3080", DeviceLevel.BUILD).devices[0].is_main


def test_only_one_device_is_the_main_one():
    """Drops the record of the old main device, which said nothing else."""
    first = K_EDITOR.main_named(K_NOTHING, "3080")
    assert K_EDITOR.main_named(first, "9060").devices == (ChosenDevice(RADEON, None, True),)


def test_a_main_device_that_was_off_goes_to_share():
    """Turns on the GPU in the processor, which the automatic rule has off."""
    choice = K_EDITOR.main_named(K_NOTHING, "integrated")
    assert choice.devices == (ChosenDevice(PROCESSOR_GPU, DeviceLevel.SHARE, True),)
    assert ChosenRule(choice).select(DESK).main() is PROCESSOR_GPU


def test_a_main_device_keeps_a_chosen_level_that_computes():
    """Leaves `use` as it is."""
    choice = K_EDITOR.level_named(K_NOTHING, "3080", DeviceLevel.USE)
    assert K_EDITOR.main_named(choice, "3080").devices == (
        ChosenDevice(GEFORCE, DeviceLevel.USE, True),)


def test_a_main_device_has_to_be_one_device():
    """Refuses a word that fits two cards."""
    with pytest.raises(AmbiguousDeviceError):
        ChoiceEditor((GEFORCE, GEFORCE_TI)).main_named(K_NOTHING, "rtx")


def test_an_architecture_no_device_has_is_built_for_and_forgotten():
    """Keeps it once, however often it is asked for."""
    once = K_EDITOR.level_named(K_NOTHING, "gfx1103", DeviceLevel.BUILD)
    assert K_EDITOR.level_named(once, "gfx1103", DeviceLevel.BUILD).targets == (K_GFX1103,)
    assert K_EDITOR.forget_named(once, "gfx1103") == K_NOTHING


def test_an_architecture_no_device_has_cannot_compute():
    """Says which level it can have."""
    with pytest.raises(DevicesError, match="gfx1103.*'build'"):
        K_EDITOR.level_named(K_NOTHING, "gfx1103", DeviceLevel.USE)


def test_a_card_that_was_taken_out_can_be_forgotten():
    """Finds it by its name in the choice, where the machine has no such device."""
    choice = DeviceChoice((ChosenDevice(GEFORCE_TI, DeviceLevel.OFF),))
    editor = ChoiceEditor((RADEON,))
    assert [chosen.device for chosen in editor.absent(choice)] == [GEFORCE_TI]
    assert editor.forget_named(choice, "3080 ti") == K_NOTHING


def test_an_unknown_name_changes_nothing():
    """Raises for a level and for forgetting alike."""
    with pytest.raises(UnknownDeviceError):
        K_EDITOR.level_named(K_NOTHING, "4090", DeviceLevel.OFF)
    with pytest.raises(UnknownDeviceError):
        K_EDITOR.forget_named(K_NOTHING, "4090")
