# test_run_limits.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests when a run of a benchmark program is given up."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.collect.run_limits import Patience, RunLimits

pytestmark = pytest.mark.small


def test_a_program_that_keeps_writing_runs_to_the_whole_limit():
    """Lets a program go on past the silence limit while its results grow, and no further."""
    patience = Patience(RunLimits(whole=100.0, silence=10.0), now=0.0)
    assert [patience.lost(9.0 * step, written=step) for step in range(1, 12)] == [""] * 11
    assert patience.lost(100.0, written=12) == "stopped after 100 s, the limit of one program"


def test_silence_counts_from_the_last_new_result():
    """Gives a program the whole silence after a result, and stops it once that has passed."""
    patience = Patience(RunLimits(whole=100.0, silence=10.0), now=0.0)
    assert patience.lost(8.0, written=1) == ""
    assert patience.lost(17.9, written=1) == ""
    assert patience.lost(18.0, written=1) == "stopped after 10 s without a new result"


def test_a_program_that_never_wrote_is_silent_from_its_start():
    """Stops a program that hangs before its first result."""
    patience = Patience(RunLimits(whole=100.0, silence=10.0), now=5.0)
    assert patience.lost(14.9, written=0) == ""
    assert patience.lost(15.0, written=0) == "stopped after 10 s without a new result"
