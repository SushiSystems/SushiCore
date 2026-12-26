# test_row_analysis.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the share, the limit and the overheads of a row on a device of round numbers."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.analyse.ceilings import Ceilings
from sushicore.hardware_report.analyse.row_analysis import Limit, RowAnalyst, relative_spread
from sushicore.hardware_report.record.model import Characteristic, Cost

from ..sample_report import K_CEILINGS, row

pytestmark = pytest.mark.small


def _analyse(**arguments):
    """Returns the analysis of a sample row."""
    return RowAnalyst(Ceilings(K_CEILINGS)).analyse("level1", row(**arguments))


@pytest.mark.parametrize(("cost", "share", "limit"), [
    (Cost(1e9, 0.0, 0.0), 0.5, Limit.COMPUTE),
    (Cost(1e8, 1e9, 5e8), 0.75, Limit.MEMORY),
])
def test_the_share_is_the_perfect_time_over_the_time_taken(cost, share, limit):
    """Takes the longer of the compute time and the memory time; the row took two seconds."""
    judged = _analyse(seconds=(2.0, 2.0, 2.0), cost=cost)
    assert (judged.share, judged.limit) == (share, limit)


def test_a_row_on_matrix_units_is_judged_by_their_rate():
    """Compares with the measured rate of the units, not with the ordinary compute rate."""
    ceilings = Ceilings([*K_CEILINGS, Characteristic("matrix_compute", "FLOP/s", 8e9, "FLOAT32")])
    judged = RowAnalyst(ceilings).analyse("gemm", row(cost=Cost(4e9, 0.0, 0.0), matrix_unit=True))
    assert (judged.share, judged.limit) == (0.5, Limit.MATRIX_UNIT)


def test_a_row_on_matrix_units_nobody_measured_has_no_share():
    """Does not take the share of the bandwidth for the share of the kernel."""
    judged = _analyse(cost=Cost(4e9, 1e9, 0.0), matrix_unit=True)
    assert (judged.share, judged.limit) == (None, Limit.UNKNOWN)


def test_a_row_that_writes_where_it_reads_fits_the_cache_of_what_it_touches():
    """Judges 16 bytes moved over 8 bytes of memory by the bandwidth at 8 bytes."""
    ceilings = Ceilings([Characteristic("read_bandwidth", "B/s", 32.0, size=8),
                         Characteristic("read_bandwidth", "B/s", 2.0, size=16)])
    judged = RowAnalyst(ceilings).analyse("level1", row(cost=Cost(0.0, 8.0, 8.0)))
    assert judged.share == 0.5


def test_a_row_shorter_than_its_launches_is_bound_by_them():
    """Names the launches where three of them take longer than the work."""
    judged = _analyse(seconds=(4e-5,) * 3, cost=Cost(1e4, 0.0, 0.0), dispatches=3)
    assert judged.limit is Limit.LAUNCH
    assert judged.launch_share == pytest.approx(0.75)


def test_a_row_without_a_cost_has_no_share():
    """Leaves the share unknown, and still states the rate."""
    judged = _analyse(cost=None, seconds=(2.0, 2.0))
    assert (judged.share, judged.limit, judged.rate) == (None, Limit.UNKNOWN, 0.5)


def test_the_host_share_is_the_wall_time_off_the_device():
    """Compares the two medians."""
    assert _analyse(seconds=(1.0,) * 3, wall=(4.0,) * 3).host_share == 0.75


def test_the_spread_is_the_distance_between_the_quartiles():
    """Ignores one wild sample, which a range would not."""
    assert relative_spread((10.0, 10.0, 10.0, 10.0, 90.0)) == 0.0
    assert relative_spread((8.0, 9.0, 10.0, 11.0, 12.0)) == pytest.approx(0.2)
