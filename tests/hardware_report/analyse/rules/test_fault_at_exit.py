# test_fault_at_exit.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the rule for programs that fail while they close."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.analyse.finding import Severity
from sushicore.hardware_report.analyse.rules.dead_program import DeadProgramRule
from sushicore.hardware_report.analyse.rules.fault_at_exit import FaultAtExitRule
from sushicore.hardware_report.record.model import ProgramEnd

from ...sample_report import device, fleet, row, run

pytestmark = pytest.mark.small


def test_a_device_has_one_note_for_all_its_programs():
    """Counts the programs in one line, and calls none of them dead."""
    faults = [run(row(), end=ProgramEnd.FAULT_AT_EXIT, exit_meaning="it stopped") for _ in range(2)]
    sample = fleet(device(*faults, run(row())))
    found, = FaultAtExitRule().find(sample)
    assert (found.severity, found.message) == (
        Severity.NOTE, "2 of 3 programs failed while they closed, with every row written; it stopped")
    assert list(DeadProgramRule().find(sample)) == []


def test_a_device_whose_programs_closed_is_left_alone():
    """Finds nothing without such a program."""
    assert list(FaultAtExitRule().find(fleet(device(run(row()))))) == []
