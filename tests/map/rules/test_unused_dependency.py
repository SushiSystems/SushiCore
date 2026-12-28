# test_unused_dependency.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the rule for declared dependencies nothing includes."""

from __future__ import annotations

import pytest

from sushicore.map.rules.unused_dependency import UnusedDependencyRule

from .rule_sample import found, library


pytestmark = pytest.mark.small


def test_unused_dependency_points_at_the_cmake_line():
    """Reports the line that declares a dependency no file includes."""
    contents = {
        **library("a", "b"), **library("b"), "modules/a/a.cpp": "\n", "modules/b/b.hpp": "\n"
    }
    (finding,) = found(UnusedDependencyRule(), contents)
    assert (finding.message, str(finding.where[0])) == ("a -> b", "modules/a/CMakeLists.txt:1")
