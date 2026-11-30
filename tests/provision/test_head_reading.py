# test_head_reading.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for what git answered when asked for a checkout's HEAD."""

from __future__ import annotations

import pytest

from sushicore.provision.head_reading import HeadReading
from sushicore.provision.head_state import HeadState


@pytest.mark.small
def test_a_failed_reading_carries_no_commit():
    """Check that a reading built without a commit holds an empty one."""
    assert HeadReading(HeadState.UNREADABLE, message="fatal").commit == ""
