# test_exit_codes.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what an exit code says about how a program ended."""

from __future__ import annotations

import signal

import pytest

from sushicore.hardware_report.collect.exit_codes import exit_meaning, program_end
from sushicore.hardware_report.record.model import ProgramEnd

pytestmark = pytest.mark.small


@pytest.mark.parametrize(("code", "end"), [
    (0, ProgramEnd.FINISHED), (1, ProgramEnd.FAILED), (-11, ProgramEnd.CRASHED),
    (0xC0000005, ProgramEnd.CRASHED), (-1073741819, ProgramEnd.CRASHED),
])
def test_a_code_tells_a_failure_from_a_crash(code, end):
    """Takes a signal and a Windows exception, signed or not, for a crash."""
    assert program_end(code) is end


@pytest.mark.parametrize(("code", "said"), [
    (0xC0000135, "a library it needs"), (0xC000001D, "an instruction this processor does not have"),
    (-int(signal.SIGTERM), "SIGTERM"), (1, ""),
])
def test_a_code_is_said_in_words(code, said):
    """Says what the code means, and nothing for a code that says no more than itself."""
    meaning = exit_meaning(code)
    assert said in meaning and bool(meaning) == bool(said)
