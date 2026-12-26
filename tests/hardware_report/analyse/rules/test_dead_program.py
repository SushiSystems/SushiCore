# test_dead_program.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what is said about a program that died."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.analyse.finding import Severity
from sushicore.hardware_report.analyse.rules.dead_program import DeadProgramRule
from sushicore.hardware_report.record.model import ProgramEnd, RowName

from ...sample_report import device, fleet, row, run

pytestmark = pytest.mark.small


@pytest.mark.parametrize(("rows", "unfinished", "place"), [
    ((row(),), RowName("Gemm", "HALF", 8), "at Gemm HALF 8"),
    ((row(),), None, "after Dot FLOAT32 1024"),
    ((), None, "before its first row"),
])
def test_the_row_it_struck_at_is_named(rows, unfinished, place):
    """Says where as closely as the program told, with what the exit code means."""
    dead = run(*rows, end=ProgramEnd.CRASHED, unfinished=unfinished, exit_meaning="bad memory")
    found, = DeadProgramRule().find(fleet(device(dead, run(row()))))
    assert (found.severity, found.message) == (Severity.BROKEN, f"crashed; {place}; bad memory")
