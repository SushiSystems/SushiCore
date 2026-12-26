# test_device_board.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the steps of a picker."""

from __future__ import annotations

import pytest

from sushicore.devices import DeviceChoice
from sushicore.devices.device_board import DeviceBoard

from .sample_devices import DESK, GEFORCE, PROCESSOR, RADEON

pytestmark = pytest.mark.small


def _board() -> DeviceBoard:
    """Return a board of the desk machine without a choice."""
    return DeviceBoard(DESK, DeviceChoice())


def _levels(board: DeviceBoard) -> list[str]:
    """Return the level of each row."""
    return [selected.level.value for selected in board.selection().devices]


def test_the_focus_goes_round():
    """Moves from the first row to the last and back."""
    board = _board()
    board.move(-1)
    assert DESK[board.focus] is PROCESSOR
    board.move(1)
    assert DESK[board.focus] is GEFORCE


def test_a_level_starts_from_the_automatic_one_and_stops_at_the_ends():
    """Lowers the first card three times and once more, and raises it by one."""
    board = _board()
    assert _levels(board) == ["share", "share", "off", "share"]
    for _ in range(4):
        board.raise_level(-1)
    assert _levels(board)[0] == "off"
    board.raise_level(1)
    assert _levels(board)[0] == "build"


def test_a_row_becomes_the_main_one_and_is_forgotten_again():
    """Takes the role from the Radeon and gives it back."""
    board = _board()
    board.make_main()
    assert board.selection().main() is GEFORCE
    board.forget()
    assert board.selection().main() is RADEON
    assert board.choice == DeviceChoice()
