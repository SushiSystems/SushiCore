# loader_errors.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tells why Windows could not load a program, in words and without a window."""

from __future__ import annotations

import ctypes
import sys
from pathlib import Path

from .error_mode_api import ErrorModeApi
from .errors import SushiCoreError

#: Windows hands a critical error to the program in place of showing a window about it.
K_FAIL_CRITICAL_ERRORS = 0x0001

#: What each exit code of a program the loader stopped means.
K_LOADER_FAILURES = {
    0xC0000135: "a library it needs is in no folder on PATH",
    0xC0000139: "a library on PATH lacks a function it calls, so it is of another version",
}


class ProgramStartError(SushiCoreError):
    """Reports a program that Windows could not start because of a library it loads."""


def keep_loader_windows_closed(kernel32: ErrorModeApi | None = None,
                               platform: str | None = None) -> bool:
    """Let a program that cannot load a library end with an exit code, and report whether it does.

    Windows otherwise shows a window for each such program and waits for a person to close it. The
    setting holds for the programs this process starts, and for no program a CTest run starts.

    Args:
        kernel32: The Windows calls; those of this machine when None.
        platform: The platform name to test against ``"win32"``; ``sys.platform`` when None.
    """
    if (platform if platform is not None else sys.platform) != "win32":
        return False
    api = kernel32 if kernel32 is not None else ctypes.WinDLL("kernel32")
    api.SetErrorMode(api.GetErrorMode() | K_FAIL_CRITICAL_ERRORS)
    return True


def require_started(program: Path, code: int) -> int:
    """Return *code*, the exit code of *program*, unless it says that the program never started.

    Raises:
        ProgramStartError: A library is missing or of another version; the message says which.
    """
    reason = K_LOADER_FAILURES.get(code & 0xFFFFFFFF)
    if reason is not None:
        raise ProgramStartError(
            f"{program.name} did not start: {reason} (exit code {code & 0xFFFFFFFF:#010x}).")
    return code
