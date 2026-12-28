# test_detach.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests `map detach`."""

from __future__ import annotations

import pytest

from ..command_sample import run_map


pytestmark = pytest.mark.small

def test_detach_counts_what_still_needs_a_module():
    """Reports the modules, includes and files that hold scene in place."""
    code, text = run_map("detach", "scene")
    assert code == 0 and "1 modules still need it, through 1 includes in 1 files" in text


def test_detach_says_so_when_nothing_holds_the_module():
    """Reports a clean removal for a module nobody uses."""
    assert run_map("detach", "audio") == (0, "nothing outside depends on audio; it comes out clean")
