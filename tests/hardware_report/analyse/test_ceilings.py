# test_ceilings.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what a device's measured characteristics allow a kernel."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.analyse.ceilings import Ceilings
from sushicore.hardware_report.record.model import Characteristic

pytestmark = pytest.mark.small

K_CACHED = Ceilings([
    Characteristic("read_bandwidth", "B/s", 50.0, size=1000),
    Characteristic("read_bandwidth", "B/s", 400.0, size=8000),
    Characteristic("read_bandwidth", "B/s", 90.0, size=64000),
    Characteristic("copy_bandwidth", "B/s", 100.0),
    Characteristic("compute", "FLOP/s", 7.0, dtype="FLOAT64"),
])


@pytest.mark.parametrize(("working_set", "rate"), [(10, 400.0), (8000, 400.0), (8001, 100.0),
                                                   (1e9, 100.0)])
def test_a_working_set_gets_the_best_cache_it_fits(working_set, rate):
    """Takes the best rate of any size at least as large, and the copy past the last size."""
    assert K_CACHED.bytes_per_second(working_set) == rate


def test_a_copy_measured_at_each_size_counts_for_the_sets_it_fits():
    """Takes the copy at a size where it beats the read, and the last copy past every size."""
    ceilings = Ceilings([
        Characteristic("read_bandwidth", "B/s", 50.0, size=1000),
        Characteristic("copy_bandwidth", "B/s", 300.0, size=1000),
        Characteristic("copy_bandwidth", "B/s", 20.0, size=8000),
        Characteristic("read_bandwidth", "B/s", 30.0, size=8000),
    ])
    assert [ceilings.bytes_per_second(size) for size in (1000, 1001, 1e9)] == [300.0, 30.0, 30.0]


def test_a_narrow_type_may_be_computed_in_a_wider_one():
    """Gives HALF the rate of FLOAT32 on a device that converts it, and FLOAT32 its own."""
    ceilings = Ceilings([Characteristic("compute", "FLOP/s", rate, dtype=dtype)
                         for dtype, rate in (("HALF", 2.0), ("FLOAT32", 9.0), ("FLOAT64", 4.0))])
    assert [ceilings.operations_per_second(dtype) for dtype in ("HALF", "FLOAT32", "FLOAT64")] \
        == [9.0, 9.0, 4.0]


def test_the_matrix_units_have_a_ceiling_of_their_own():
    """Keeps their rate out of the ceiling of the ordinary units."""
    ceilings = Ceilings([Characteristic("matrix_compute", "FLOP/s", 80.0, dtype="HALF"),
                         Characteristic("compute", "FLOP/s", 9.0, dtype="HALF")])
    assert (ceilings.matrix_operations_per_second("HALF"), ceilings.operations_per_second("HALF")) \
        == (80.0, 9.0)


def test_a_complex_type_has_the_ceiling_of_its_real_type():
    """Judges COMPLEX64 by FLOAT64 arithmetic."""
    assert K_CACHED.operations_per_second("COMPLEX64") == 7.0


def test_what_was_not_measured_is_not_known():
    """Returns nothing, which is not the same as zero."""
    empty = Ceilings([])
    assert (empty.operations_per_second("FLOAT32"), empty.bytes_per_second(1), empty.launch_seconds) \
        == (None, None, None)
