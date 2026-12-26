# test_automatic_rule.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the levels nobody chose."""

from __future__ import annotations

import pytest

from sushicore.devices import AutomaticRule

from .sample_devices import DESK, PROCESSOR, PROCESSOR_GPU

pytestmark = pytest.mark.small


def test_a_card_turns_the_processor_gpu_off_and_nothing_else():
    """Leaves the processor on beside two cards."""
    assert [s.device for s in AutomaticRule().select(DESK).devices
            if s.level.value == "off"] == [PROCESSOR_GPU]


def test_no_level_counts_as_chosen():
    """Lets a listing show which levels are the rule's."""
    assert not any(s.is_chosen for s in AutomaticRule().select(DESK).devices)


def test_a_processor_gpu_alone_is_on():
    """Computes on the only GPU there is."""
    selection = AutomaticRule().select((PROCESSOR, PROCESSOR_GPU))
    assert selection.main() is PROCESSOR_GPU
