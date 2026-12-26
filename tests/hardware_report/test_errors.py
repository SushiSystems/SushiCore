# test_errors.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that a command line can catch every failure of the hardware report as one kind."""

from __future__ import annotations

import pytest

from sushicore.errors import SushiCoreError
from sushicore.hardware_report.errors import KitError, ReportFormatError, SuiteError

pytestmark = pytest.mark.small


@pytest.mark.parametrize("error", [KitError, ReportFormatError, SuiteError])
def test_every_failure_reaches_the_entry_point_as_a_message(error):
    """Derives from the error a CLI's entry point prints without a traceback."""
    assert issubclass(error, SushiCoreError)
