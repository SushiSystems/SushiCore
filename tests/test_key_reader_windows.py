# test_key_reader_windows.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests reading keys of a Windows console."""

from __future__ import annotations

import pytest

from sushicore.key_reader import Key
from sushicore.key_reader_windows import WindowsKeyReader

pytestmark = pytest.mark.small


@pytest.mark.parametrize(("typed", "key"), [
    ("\xe0H", Key.UP), ("\x00P", Key.DOWN), ("\xe0K", Key.LEFT), ("\xe0M", Key.RIGHT),
    ("\xe0G", Key.OTHER), ("\r", Key.ENTER), ("\x1b", Key.ESCAPE), ("m", "m"),
])
def test_a_key_is_read_whole(typed, key):
    """Reads the code behind a prefix together with it."""
    characters = iter(typed)
    assert WindowsKeyReader(lambda: next(characters)).read() == key
    assert list(characters) == []


def test_control_c_stops_the_program():
    """Raises what Python raises for it elsewhere."""
    with pytest.raises(KeyboardInterrupt):
        WindowsKeyReader(lambda: "\x03").read()
