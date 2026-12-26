# test_model.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the plain data of a report."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.record.model import Cost

pytestmark = pytest.mark.small


def test_a_cost_moves_what_it_reads_and_what_it_writes():
    """Adds both directions."""
    assert Cost(1.0, 300.0, 100.0).moved_bytes == 400.0
