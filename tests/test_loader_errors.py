# test_loader_errors.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the words for a program Windows could not load, and the setting that keeps its window away."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from sushicore.loader_errors import (ProgramStartError, keep_loader_windows_closed,
                                     require_started)


class _Mode:
    """Holds the error mode of one process."""

    def __init__(self, mode: int) -> None:
        """Start with *mode*."""
        self.mode = mode

    def GetErrorMode(self) -> int:  # noqa: N802
        """Return the mode."""
        return self.mode

    def SetErrorMode(self, mode: int, /) -> int:  # noqa: N802
        """Take the new mode and return the old."""
        old, self.mode = self.mode, mode
        return old


@pytest.mark.small
def test_the_mode_gains_the_bit_and_keeps_its_others():
    """Check that a mode the caller's own parent set survives."""
    api = _Mode(0x8000)
    assert keep_loader_windows_closed(api, "win32") is True
    assert api.mode == 0x8001


@pytest.mark.small
def test_another_system_has_no_such_mode():
    """Check that no Windows call is made elsewhere."""
    api = _Mode(0)
    assert keep_loader_windows_closed(api, "linux") is False
    assert api.mode == 0


@pytest.mark.small
@pytest.mark.parametrize("code, words", [(0xC0000135, "in no folder on PATH"),
                                         (0xC0000135 - 2**32, "in no folder on PATH"),
                                         (0xC0000139, "another version")])
def test_a_code_of_the_loader_names_the_program_and_the_reason(code, words):
    """Check that the code is read whether the caller took it signed or not."""
    with pytest.raises(ProgramStartError, match=rf"core\.exe did not start: .*{words}"):
        require_started(Path("/tree/core.exe"), code)


@pytest.mark.small
@pytest.mark.parametrize("code", [0, 1, -11, 0xC0000005])
def test_the_code_of_a_program_that_started_is_passed_on(code):
    """Check that a failure of the program itself is not put on the loader."""
    assert require_started(Path("core.exe"), code) == code


@pytest.mark.medium
@pytest.mark.skipif(sys.platform != "win32", reason="the error mode is a setting of Windows")
def test_a_process_started_afterwards_inherits_the_mode():
    """Check with the real calls that a child holds the bit its parent set."""
    child = "import ctypes; print(ctypes.windll.kernel32.GetErrorMode() & 1)"
    parent = ("import subprocess, sys; from sushicore.loader_errors import keep_loader_windows_closed; "
              "keep_loader_windows_closed(); "
              f"print(subprocess.run([sys.executable, '-c', {child!r}], capture_output=True, text=True).stdout)")
    found = subprocess.run([sys.executable, "-c", parent], capture_output=True, text=True, check=True)
    assert found.stdout.strip() == "1"
