# test_percentage.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests how a share is written."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.analyse.percentage import percentage

pytestmark = pytest.mark.small


@pytest.mark.parametrize(("share", "text"), [
    (2.6, "260%"), (0.104, "10%"), (0.01, "1%"), (0.0, "0%"),
    (0.0094, "0.9%"), (0.000321, "0.03%"), (0.0000012, "0.0001%"),
])
def test_a_share_below_one_percent_keeps_a_digit(share: float, text: str):
    """Writes whole percents, and never rounds a slow kernel down to nothing."""
    assert percentage(share) == text
