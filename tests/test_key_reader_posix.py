# test_key_reader_posix.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests reading keys of a POSIX terminal."""

from __future__ import annotations

import pytest

from sushicore.key_reader import Key
from sushicore.key_reader_posix import PosixKeyReader

pytestmark = pytest.mark.small


@pytest.mark.parametrize(("sent", "key"), [
    (b"\x1b[A", Key.UP), (b"\x1bOB", Key.DOWN), (b"\x1b[D", Key.LEFT), (b"\x1b[C", Key.RIGHT),
    (b"\x1b", Key.ESCAPE), (b"\r", Key.ENTER), (b"\n", Key.ENTER), (b"m", "m"),
    ("\u015f".encode(), "\u015f"), (b"\x1b[3~", Key.OTHER), (b"\x01", Key.OTHER), (b"", Key.OTHER),
])
def test_what_a_key_sends_is_one_key(sent, key):
    """Tells the escape key from the arrows, which start with the same byte."""
    assert PosixKeyReader(lambda: sent).read() == key


def test_control_c_stops_the_program():
    """Raises what Python raises for it elsewhere, since a raw terminal sends no signal."""
    with pytest.raises(KeyboardInterrupt):
        PosixKeyReader(lambda: b"\x03").read()
