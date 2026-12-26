# test_selection_rule.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which device is the main one."""

from __future__ import annotations

from dataclasses import replace

import pytest

from sushicore.devices import pick_main

from .sample_devices import GEFORCE, PROCESSOR, PROCESSOR_GPU, RADEON

pytestmark = pytest.mark.small


@pytest.mark.parametrize("devices", [
    (GEFORCE, RADEON), (RADEON, GEFORCE), (PROCESSOR, PROCESSOR_GPU, RADEON),
])
def test_the_card_with_the_most_memory_is_the_main_one(devices):
    """Gives one answer whatever the order of the devices."""
    assert pick_main(devices) is RADEON


def test_a_card_comes_before_a_processor_gpu_with_more_memory():
    """Looks at the kind before the memory, which such a GPU borrows from the system."""
    assert pick_main((replace(PROCESSOR_GPU, memory_bytes=64 << 30), GEFORCE)) is GEFORCE


def test_equal_cards_are_ordered_by_their_ids():
    """Picks the same one of two equal cards on every start."""
    twin = replace(GEFORCE, uuid="0" * 32, pci="0000:05:00.0")
    assert pick_main((GEFORCE, twin)) is pick_main((twin, GEFORCE)) is twin


def test_no_device_is_no_main_device():
    """Returns None for an empty machine."""
    assert pick_main(()) is None
