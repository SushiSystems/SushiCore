# test_choice_text.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the text form of a choice."""

from __future__ import annotations

import pytest

from sushicore.devices import (
    ChoiceFormatError, ChosenDevice, DeviceChoice, DeviceLevel, TargetArchitecture,
    UnknownVersionError, read_choice, write_choice,
)

from .sample_devices import GEFORCE, PROCESSOR, RADEON

pytestmark = pytest.mark.small

K_DEVICE = "format_version 1\ndevice\nkind card\nname A\n"


def test_a_choice_comes_back_as_it_was():
    """Writes every kind of entry and reads the same choice."""
    choice = DeviceChoice((ChosenDevice(GEFORCE, None, True), ChosenDevice(RADEON, DeviceLevel.USE),
                           ChosenDevice(PROCESSOR, DeviceLevel.OFF)),
                          (TargetArchitecture("amd", "gfx1103"),))
    assert read_choice(write_choice(choice)) == choice


def test_an_empty_choice_is_its_version_alone():
    """Gives a person who forgot every choice a file that says so."""
    assert write_choice(DeviceChoice()) == "format_version 1\n"
    assert read_choice("format_version 1\n") == DeviceChoice()


@pytest.mark.parametrize(("text", "says"), [
    ("", "format_version"), ("device\n", "line 1"), ("format_version one", "line 1"),
    ("format_version 0", "no format version 0"), ("format_version 1\nlevel off", "line 2"),
    ("format_version 1\narchitecture_only gfx1200", "line 2"),
    (K_DEVICE, "no 'end'"), (K_DEVICE + "name B\nend", "line 5: 'name' stands twice"),
    (K_DEVICE + "colour red\npci 1\nend", "line 5: a device has no 'colour'"),
    (K_DEVICE + "level half\npci 1\nend", "line 5: .*half"),
    (K_DEVICE + "memory_bytes much\npci 1\nend", "line 5: .*much"),
    ("format_version 1\ndevice\nname A\nend", "line 4: .*kind"),
    ("format_version 1\n" + "device\nkind card\nname A\nmain\nend\n" * 2, "two devices"),
], ids=lambda value: None)
def test_a_broken_text_is_refused_with_its_place(text, says):
    """Names the line, or what is missing."""
    with pytest.raises(ChoiceFormatError, match=says):
        read_choice(text)


def test_a_newer_version_is_told_apart_from_a_broken_text():
    """Names both versions, and reads nothing after the first line."""
    with pytest.raises(UnknownVersionError, match=r"version 7.*up to 1"):
        read_choice("format_version 7\nwhatever comes")
