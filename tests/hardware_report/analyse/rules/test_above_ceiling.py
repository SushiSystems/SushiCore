# test_above_ceiling.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which rows count as too fast to be true."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.analyse.rules.above_ceiling import AboveCeilingRule

from ...sample_report import device, fleet, row, run

pytestmark = pytest.mark.small


@pytest.mark.parametrize(("seconds", "count"), [(0.5, 1), (0.9, 0), (2.0, 0)])
def test_a_row_past_its_ceiling_is_named(seconds, count):
    """Allows for noise just above the ceiling."""
    found = list(AboveCeilingRule().find(fleet(device(run(row(seconds=(seconds,) * 3))))))
    assert len(found) == count
