# test_terminal_summary.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what the terminal says about a fleet."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.analyse.finding import Finding, Severity
from sushicore.hardware_report.analyse.terminal_summary import summary_lines
from sushicore.hardware_report.record.model import Characteristic, ProgramEnd

from ..sample_report import device, fleet, row, run

pytestmark = pytest.mark.small

K_FOUND = [Finding(Severity.SLOW, "rule", "Alpha", f"k{i}", "slow") for i in range(5)]


def test_a_device_is_said_with_its_programs_and_ceilings():
    """States how many programs finished and the measured rates."""
    sample = fleet(device(run(row()), run(program="gemm", end=ProgramEnd.CRASHED)))
    text = "\n".join(summary_lines(sample, []))
    assert "1 of 2 programs finished, 1 rows" in text
    assert "FLOAT32 1 GFLOP/s, copy 1 GB/s, launch 10 us" in text


def test_the_copy_past_every_cache_is_the_one_stated():
    """Leaves the faster copies of small sets out, and names the matrix units."""
    before = (Characteristic("matrix_compute", "FLOP/s", 2e14, "HALF"),
              Characteristic("copy_bandwidth", "B/s", 9e12, size=16),
              Characteristic("copy_bandwidth", "B/s", 8e11, size=1024))
    text = "\n".join(summary_lines(fleet(device(before=before)), []))
    assert "HALF on matrix units 200 TFLOP/s, copy 800 GB/s" in text and "9 TB/s" not in text


def test_a_long_list_is_cut_and_says_so():
    """Counts what is not shown."""
    text = "\n".join(summary_lines(fleet(device()), K_FOUND, shown=2))
    assert "Slow: 5" in text and "3 more; --all" in text and "k2" not in text


def test_all_of_a_list_is_shown_on_demand():
    """Prints every finding for None."""
    assert "k4" in "\n".join(summary_lines(fleet(device()), K_FOUND, shown=None))


def test_a_rate_takes_the_prefix_that_keeps_it_short():
    """Writes 58 000 billion operations a second as 58 T."""
    fast = Characteristic("compute", "FLOP/s", 5.8e13, "FLOAT32")
    text = "\n".join(summary_lines(fleet(device(before=(fast,))), []))
    assert "FLOAT32 58 TFLOP/s" in text
