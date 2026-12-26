# test_unstable_timing.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which programs count as noisy."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.analyse.rules.unstable_timing import UnstableTimingRule

from ...sample_report import device, fleet, row, run

pytestmark = pytest.mark.small


def test_the_noisy_rows_of_a_program_are_counted():
    """Reports a program once and names its worst row."""
    rows = (row(size=8), row(size=64, seconds=(1.0, 2.0, 3.0)))
    found, = UnstableTimingRule().find(fleet(device(run(*rows))))
    assert found.message == "1 of 2 rows spread by more than 15%; Dot FLOAT32 64 by 50%"


def test_a_steady_program_is_left_alone():
    """Finds nothing in equal samples."""
    assert list(UnstableTimingRule().find(fleet(device(run(row()))))) == []
