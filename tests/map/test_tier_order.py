# test_tier_order.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the tier order the settings of a repository declare."""

from __future__ import annotations

import pytest

from sushicore.map.tier_order import TierOrder


pytestmark = pytest.mark.small


K_ORDER = TierOrder(("low", "left", "right", "high"), ("left", "right"))


def test_from_settings_reads_both_tuples():
    """Takes the tiers and the domain tiers from the text of a settings file."""
    text = 'K_TIER_ORDER: tuple[str, ...] = ("a", "b", "c")\nK_DOMAIN_TIERS = ("b", "c")\n'
    assert TierOrder.from_settings(text) == TierOrder(("a", "b", "c"), ("b", "c"))


@pytest.mark.parametrize("text", ["", "K_TIER_ORDER = tiers()", "def ("])
def test_from_settings_is_empty_without_a_literal_order(text):
    """Declares no tier when the text holds none that can be read without running it."""
    assert TierOrder.from_settings(text) == TierOrder()


@pytest.mark.parametrize(("source", "target", "upward"), [
    ("modules/low/a", "modules/high/b", True),
    ("modules/high/b", "modules/low/a", False),
    ("modules/low/a", "modules/low/b", False),
    ("modules/left/a", "modules/right/b", True),
    ("modules/high/a", "applications/b", True),
    ("applications/b", "modules/high/a", False),
    ("modules/low/a", "tools/b", False),
])
def test_is_upward_follows_the_order(source, target, upward):
    """Allows the way down and the own tier, and refuses the way up and across the domains."""
    assert K_ORDER.is_upward(source, target) is upward
