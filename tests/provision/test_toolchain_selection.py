# test_toolchain_selection.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for the toolchain components a run selects."""

from __future__ import annotations

import pytest

from sushicore.provision.toolchain_selection import ToolchainSelection

pytestmark = pytest.mark.small


def test_the_default_selection_selects_nothing():
    """Check that no component is selected by default."""
    assert ToolchainSelection() == ToolchainSelection(frozenset(), gpu=False)


def test_a_selection_includes_the_toolchains_it_names():
    """Check that a toolchain is asked for by its name."""
    chosen = ToolchainSelection(frozenset({"oneapi"}))
    assert (chosen.includes("oneapi"), chosen.includes("intel-llvm")) == (True, False)
