# test_device_name.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what a typed word means on a machine."""

from __future__ import annotations

from dataclasses import replace

import pytest

from sushicore.devices import AmbiguousDeviceError, DeviceName, UnknownDeviceError, word_for

from .sample_devices import DESK, GEFORCE, GEFORCE_TI, PROCESSOR, PROCESSOR_GPU, RADEON

pytestmark = pytest.mark.small


@pytest.mark.parametrize(("word", "expected"), [
    ("nvidia", [GEFORCE]), ("AMD", [RADEON, PROCESSOR_GPU]), ("integrated", [PROCESSOR_GPU]),
    ("cpu", [PROCESSOR]), ("gfx1200", [RADEON]), ("9060", [RADEON]), ("rx 9060xt", [RADEON]),
    ("ryzen", [PROCESSOR]), ("11111111-2222", [GEFORCE]), ("GPU-11111111", [GEFORCE]),
    ("03:00.0", [RADEON]), ("0000:01:00.0", [GEFORCE]), ("intel", []), ("gfx1100", []), ("", []),
])
def test_a_word_fits_these_devices(word, expected):
    """Tries each form a word can have; a maker never means the processor."""
    assert list(DeviceName(word).among(DESK)) == expected


def test_a_whole_model_name_wins_over_the_start_of_another():
    """Takes the RTX 3080 for `3080`, and both cards for a word both names hold inside."""
    cards = (GEFORCE_TI, GEFORCE)
    assert DeviceName("3080").among(cards) == (GEFORCE,)
    assert DeviceName("3080 ti").among(cards) == (GEFORCE_TI,)
    assert DeviceName("rtx").among(cards) == cards


def test_one_device_is_asked_for_and_several_fit():
    """Lists the devices with what tells them apart."""
    with pytest.raises(AmbiguousDeviceError, match=r"11111111.*99999999"):
        DeviceName("rtx").one_of((GEFORCE, GEFORCE_TI))


def test_an_unknown_name_lists_the_devices_there_are():
    """Names the word and every device."""
    with pytest.raises(UnknownDeviceError, match=r"'4090'.*RTX 3080.*Ryzen"):
        DeviceName("4090").one_of(DESK)


def test_the_one_device_is_returned():
    """Returns the device a word fits alone."""
    assert DeviceName("3080").one_of(DESK) is GEFORCE


@pytest.mark.parametrize(("device", "machine", "word"), [
    (GEFORCE, DESK, "3080"), (PROCESSOR_GPU, DESK, "integrated"), (PROCESSOR, DESK, "cpu"),
    (GEFORCE_TI, (GEFORCE_TI, PROCESSOR), "3080"),
    (GEFORCE_TI, (GEFORCE, GEFORCE_TI), "0000:02:00.0"),
    (RADEON, (RADEON, replace(RADEON, pci="0000:05:00.0")), "0000:03:00.0"),
    (replace(RADEON, architecture="", pci=""), (replace(RADEON, architecture="", pci=""),), "9060"),
])
def test_the_word_for_a_device_fits_it_alone(device, machine, word):
    """Checks the word against what a person would type, and that it is read back as that device."""
    assert word_for(device, machine) == word
    assert DeviceName(word).one_of(machine) == device
