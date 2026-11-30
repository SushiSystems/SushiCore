# test_head_state.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for the outcome of asking git for a checkout's HEAD."""

from __future__ import annotations

import pytest

from sushicore.provision.head_state import HeadState


@pytest.mark.small
def test_the_states_carry_their_names():
    """Check that the three outcomes keep their values."""
    assert [state.value for state in HeadState] == ["read", "untrusted", "unreadable"]
