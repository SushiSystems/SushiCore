# test_key_reader.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that each platform has its reader."""

from __future__ import annotations

import os

import pytest

from sushicore.key_reader import current_key_reader
from sushicore.key_reader_posix import PosixKeyReader
from sushicore.key_reader_windows import WindowsKeyReader

pytestmark = pytest.mark.small


def test_this_platform_has_a_reader():
    """Returns the reader of the system the tests run on."""
    expected = WindowsKeyReader if os.name == "nt" else PosixKeyReader
    assert isinstance(current_key_reader(), expected)
