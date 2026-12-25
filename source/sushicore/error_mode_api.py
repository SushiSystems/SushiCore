# error_mode_api.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The Windows calls that read and set what a process does about a critical error."""

from __future__ import annotations

from typing import Protocol


class ErrorModeApi(Protocol):
    """The two kernel32 calls :func:`sushicore.loader_errors.keep_loader_windows_closed` makes."""

    def GetErrorMode(self) -> int:  # noqa: N802
        """Return the error mode of this process."""
        ...

    def SetErrorMode(self, mode: int, /) -> int:  # noqa: N802
        """Set the error mode of this process, which its children start with, and return the old."""
        ...
