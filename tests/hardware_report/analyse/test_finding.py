# test_finding.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the order of severities."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.analyse.finding import Severity

pytestmark = pytest.mark.small


def test_what_is_broken_comes_first():
    """Sorts a crash before a slow kernel and a note last."""
    assert sorted(Severity) == [Severity.BROKEN, Severity.SLOW, Severity.NOTE]
