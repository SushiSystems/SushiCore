# test_below_ceiling.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which kernels count as far from their ceiling."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.analyse.rules.below_ceiling import BelowCeilingRule
from sushicore.hardware_report.record.model import Cost

from ...sample_report import device, fleet, row, run

pytestmark = pytest.mark.small


def _found(*rows) -> list[str]:
    """Returns the messages of the rule over *rows*."""
    return [finding.message for finding in BelowCeilingRule().find(fleet(device(run(*rows))))]


def test_the_worst_size_of_a_kernel_is_named():
    """Reports a kernel once, with the variant that ran."""
    rows = (row(size=8, seconds=(4.0,) * 3), row(size=64, seconds=(10.0,) * 3, variants=("tiled",)))
    assert _found(*rows) == ["10% of its compute ceiling at size 64, variant tiled"]


def test_a_kernel_near_its_ceiling_is_left_alone():
    """Finds nothing at half of the ceiling."""
    assert _found(row(seconds=(2.0,) * 3)) == []


def test_a_row_its_launch_holds_back_is_left_alone():
    """Does not blame a kernel for being short."""
    assert _found(row(seconds=(1e-4,) * 3, cost=Cost(1e3, 0.0, 0.0))) == []
