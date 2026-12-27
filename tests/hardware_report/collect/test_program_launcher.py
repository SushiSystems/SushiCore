# test_program_launcher.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests a program that ends, one that outlives its limit and one that is not there."""

from __future__ import annotations

import os
import sys

import pytest

from sushicore.hardware_report.collect.program_launcher import (
    K_KEPT_LINES, K_QUIET_ERROR_MODE, ProcessLauncher, quiet_crash_windows,
)
from sushicore.hardware_report.collect.run_limits import RunLimits


class _ErrorMode:
    """A kernel32 that records the mode it was given."""

    def __init__(self) -> None:
        """Starts with one bit of its own set."""
        self.mode = 0x8000

    def GetErrorMode(self) -> int:  # noqa: N802
        """Returns the mode."""
        return self.mode

    def SetErrorMode(self, mode: int, /) -> int:  # noqa: N802
        """Takes the mode and returns the old one."""
        old, self.mode = self.mode, mode
        return old


def _run(tmp_path, script: str, whole: float = 9.0, silence: float = 9.0):
    """Runs *script* in a Python of its own; its results go to the file `results`."""
    return ProcessLauncher().run([sys.executable, "-c", script], tmp_path, os.environ,
                                 tmp_path / "results", RunLimits(whole, silence))


@pytest.mark.medium
def test_a_program_ends_with_its_code_and_its_last_lines(tmp_path):
    """Keeps only the last lines a program printed."""
    ended = _run(tmp_path, "for i in range(100): print(i)\nraise SystemExit(3)")
    assert (ended.code, ended.stopped) == (3, "")
    assert ended.last_lines == tuple(str(i) for i in range(100 - K_KEPT_LINES, 100))


@pytest.mark.medium
def test_a_program_that_outlives_its_limit_is_killed(tmp_path):
    """Returns soon after the limit, with no code."""
    ended = _run(tmp_path, "import time; time.sleep(60)", whole=0.3)
    assert (ended.code, ended.stopped) == (None, "stopped after 0.3 s, the limit of one program")
    assert ended.seconds < 9


@pytest.mark.medium
def test_a_program_that_writes_nothing_new_is_stopped_early(tmp_path):
    """Kills a program that wrote once and then hung, long before its whole limit."""
    ended = _run(tmp_path, "import time; open('results', 'w').write('row'); time.sleep(60)",
                 silence=0.8)
    assert (ended.code, ended.stopped) == (None, "stopped after 0.8 s without a new result")
    assert ended.seconds < 9


@pytest.mark.medium
def test_a_program_that_is_not_there_never_started(tmp_path):
    """Returns no code and what the system said."""
    ended = ProcessLauncher().run([str(tmp_path / "absent")], tmp_path, {}, tmp_path / "results",
                                  RunLimits(1.0, 1.0))
    assert (ended.code, ended.stopped) == (None, "")
    assert ended.last_lines


@pytest.mark.small
def test_windows_shows_no_window_for_a_crash():
    """Adds the two bits to the mode the process had."""
    api = _ErrorMode()
    quiet_crash_windows(api, "win32")
    assert api.mode == 0x8000 | K_QUIET_ERROR_MODE


@pytest.mark.small
def test_another_system_is_left_alone():
    """Asks nothing of a system without such windows."""
    api = _ErrorMode()
    quiet_crash_windows(api, "linux")
    assert api.mode == 0x8000
