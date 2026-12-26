# test_choice_store_memory.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that the store in memory refuses what a file store refuses."""

from __future__ import annotations

import pytest

from sushicore.devices import ChoiceFormatError, DeviceChoice
from sushicore.devices.choice_store_memory import InMemoryChoiceStore

pytestmark = pytest.mark.small


def test_a_broken_text_is_refused():
    """Reads the text through the reader of the file."""
    with pytest.raises(ChoiceFormatError):
        InMemoryChoiceStore("nonsense").read()


def test_the_text_a_file_would_hold_is_kept():
    """Shows a test what was written."""
    store = InMemoryChoiceStore()
    store.write(DeviceChoice())
    assert store.text == "format_version 1\n"
