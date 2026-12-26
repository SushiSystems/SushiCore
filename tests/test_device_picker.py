# test_device_picker.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the picker of a machine's devices."""

from __future__ import annotations

import io
from types import SimpleNamespace

import pytest
from rich.console import Console as RichConsole

from sushicore.device_picker import TerminalDevicePicker
from sushicore.devices import ChosenDevice, DeviceChoice, DeviceLevel, DevicesError
from sushicore.key_reader import Key
from sushicore.key_reader_memory import InMemoryKeyReader
from sushicore.theme import Theme

from tests.devices.sample_devices import DESK, RADEON

pytestmark = pytest.mark.small


class _Rig:
    """A picker on a terminal in memory, with the keys a person presses."""

    def __init__(self, *keys: Key | str, reads_keys: bool = True, draws: bool = True) -> None:
        """Keep the keys and what kind of streams the program has."""
        self.output = io.StringIO()
        console = SimpleNamespace(theme=Theme(), console=RichConsole(
            file=self.output, force_terminal=draws, width=120, height=30, color_system=None))
        self.picker = TerminalDevicePicker(console, InMemoryKeyReader(*keys), lambda: reads_keys)

    def pick(self) -> DeviceChoice | None:
        """Ask for the devices of the desk machine."""
        return self.picker.pick(DESK, DeviceChoice())


def test_the_keys_change_the_row_in_focus():
    """Goes to the second card, lowers it by one, and makes the first the main one."""
    choice = _Rig(Key.DOWN, Key.LEFT, Key.UP, "m", "x", Key.OTHER, Key.ENTER).pick()
    assert choice is not None
    assert choice.devices[0] == ChosenDevice(RADEON, DeviceLevel.USE)
    assert [chosen.device.name for chosen in choice.devices if chosen.is_main] == [DESK[0].name]


def test_a_forgotten_choice_is_the_automatic_one():
    """Lowers a level and takes it back."""
    assert _Rig(Key.LEFT, "a", Key.ENTER).pick() == DeviceChoice()


@pytest.mark.parametrize("key", [Key.ESCAPE, "q"])
def test_leaving_keeps_the_old_choice(key):
    """Returns nothing to store."""
    assert _Rig(Key.LEFT, key).pick() is None


def test_every_device_and_level_is_drawn():
    """Shows a person the names, the levels and the keys."""
    rig = _Rig(Key.ESCAPE)
    rig.pick()
    drawn = rig.output.getvalue()
    assert all(device.name in drawn for device in DESK)
    assert all(level.value in drawn for level in DeviceLevel)
    assert "enter save" in drawn


@pytest.mark.parametrize("streams", [{"reads_keys": False}, {"draws": False}],
                         ids=["no input", "no output"])
def test_a_job_without_a_terminal_does_not_wait_for_a_key(streams):
    """Fails at once; Windows calls an empty input a terminal, so the output counts too."""
    with pytest.raises(DevicesError, match="terminal"):
        _Rig(**streams).pick()
