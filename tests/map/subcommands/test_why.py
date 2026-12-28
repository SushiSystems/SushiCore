# test_why.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests `map why`."""

from __future__ import annotations

import pytest

from ..command_sample import run_map


pytestmark = pytest.mark.small

def test_why_prints_the_line_that_creates_the_dependency():
    """Points at the include that makes app need core."""
    code, text = run_map("why", "app", "core")
    assert code == 0 and "app/main.cpp:2" in text


def test_why_says_so_when_there_is_no_dependency():
    """Answers plainly for two modules that are not connected."""
    assert run_map("why", "core", "app") == (0, "core does not depend on app")
