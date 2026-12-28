# test_finding.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the kinds a finding can be."""

from __future__ import annotations

import pytest

from sushicore.map.finding import Severity


pytestmark = pytest.mark.small


def test_severity_lists_the_most_urgent_first():
    """Keeps the order the terminal report writes its sections in."""
    assert [severity.value for severity in Severity] == ["violation", "waste", "advice"]
