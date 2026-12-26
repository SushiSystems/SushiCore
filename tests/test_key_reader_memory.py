# test_key_reader_memory.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the reader that types fixed keys."""

from __future__ import annotations

import pytest

from sushicore.key_reader import Key
from sushicore.key_reader_memory import InMemoryKeyReader

pytestmark = pytest.mark.small


def test_the_keys_come_in_their_order():
    """Returns a key and a character."""
    keys = InMemoryKeyReader(Key.UP, "m")
    assert (keys.read(), keys.read()) == (Key.UP, "m")
