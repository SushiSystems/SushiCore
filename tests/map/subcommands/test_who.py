# test_who.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests `map who`."""

from __future__ import annotations

import pytest

from ..command_sample import run_map


pytestmark = pytest.mark.small

def test_who_lists_the_users_of_a_module():
    """Names every module that depends on core, the test included."""
    code, text = run_map("who", "core")
    assert code == 0 and text.startswith("3 modules depend on core")
