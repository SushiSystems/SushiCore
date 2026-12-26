# test_size_cliff.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests where a falling rate counts as a cliff."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.analyse.rules.size_cliff import SizeCliffRule

from ...sample_report import device, fleet, row, run

pytestmark = pytest.mark.small


def _found(*rates: float) -> list[str]:
    """Returns the messages for a kernel with *rates* over growing sizes."""
    rows = [row(size=8 ** (i + 1), work=rate * 1e9) for i, rate in enumerate(rates)]
    return [finding.message for finding in SizeCliffRule().find(fleet(device(run(*rows))))]


def test_the_deepest_fall_from_the_best_rate_is_named():
    """Compares with the best smaller size, not with the one before."""
    assert _found(2.0, 10.0, 7.0, 4.0) == ["10 GFLOP/s at size 64, 4 at size 4096"]


@pytest.mark.parametrize("rates", [(1.0, 5.0, 9.0), (10.0, 8.0, 7.0), (5.0,)])
def test_a_rate_that_holds_is_left_alone(rates):
    """Finds nothing in a rate that grows, one that sinks a little, or a single size."""
    assert _found(*rates) == []
