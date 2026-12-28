# test_deps.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests `map deps`."""

from __future__ import annotations

import pytest

from ..command_sample import run_map


pytestmark = pytest.mark.small

def test_deps_lists_what_a_module_needs():
    """Names what the app module depends on."""
    code, text = run_map("deps", "app")
    assert code == 0 and "scene" in text and "core" in text
