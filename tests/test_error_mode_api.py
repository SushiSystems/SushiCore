# test_error_mode_api.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that the error mode is set through an object holding only the two kernel32 calls."""

from __future__ import annotations

import pytest

from sushicore.loader_errors import K_FAIL_CRITICAL_ERRORS, keep_loader_windows_closed


class _TwoCalls:
    """A kernel32 with the two calls, which records the modes it was given."""

    def __init__(self) -> None:
        """Start with no mode set."""
        self.given: list[int] = []

    def GetErrorMode(self) -> int:  # noqa: N802
        """Return the mode of a process nobody set one in."""
        return 0

    def SetErrorMode(self, mode: int, /) -> int:  # noqa: N802
        """Record the mode."""
        self.given.append(mode)
        return 0


@pytest.mark.small
def test_the_two_calls_are_all_the_setting_needs():
    """Check that nothing else of kernel32 is asked for."""
    api = _TwoCalls()
    assert keep_loader_windows_closed(api, "win32") is True
    assert api.given == [K_FAIL_CRITICAL_ERRORS]
