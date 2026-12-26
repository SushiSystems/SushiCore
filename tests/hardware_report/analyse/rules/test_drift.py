# test_drift.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which devices count as slowed down."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.analyse.rules.drift import DriftRule
from sushicore.hardware_report.record.model import Characteristic

from ...sample_report import device, fleet

pytestmark = pytest.mark.small


@pytest.mark.parametrize(("late", "messages"), [
    (Characteristic("compute", "FLOP/s", 8e8, dtype="FLOAT32"),
     ["80% of its first rate was left at the end of the suite"]),
    (Characteristic("compute", "FLOP/s", 9.5e8, dtype="FLOAT32"), []),
    (Characteristic("launch", "s", 1e-6), []),
    (Characteristic("compute", "FLOP/s", 1.0, dtype="FLOAT64"), []),
])
def test_a_rate_that_was_lost_is_named(late, messages):
    """Compares a rate with its own first value, and passes over times and unmatched rates."""
    found = DriftRule().find(fleet(device(after=(late,))))
    assert [finding.message for finding in found] == messages
