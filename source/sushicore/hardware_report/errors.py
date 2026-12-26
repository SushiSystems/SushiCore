# errors.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Defines what the hardware report raises."""

from __future__ import annotations

from ..errors import SushiCoreError


class HardwareReportError(SushiCoreError):
    """Reports a failure of the hardware report; the message is for the person at the terminal."""


class ReportFormatError(HardwareReportError):
    """Reports a file that is not in the form its reader was written for."""


class SuiteError(HardwareReportError):
    """Reports a benchmark suite that cannot be run on this machine."""


class KitError(HardwareReportError):
    """Reports a kit that cannot be put together."""
