# test_upward_dependency.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the rule for dependencies against the tier order."""

from __future__ import annotations

import pytest

from sushicore.map.rules.upward_dependency import UpwardDependencyRule

from .rule_sample import found, library


pytestmark = pytest.mark.small


def _contents(source: str, target: str) -> dict[str, str]:
    """Returns a module `a` in the tier *source* that includes `b` in the tier *target*."""
    return {
        "tools/settings.py": 'K_TIER_ORDER: tuple[str, ...] = ("low", "high")\n',
        **library("a", "b", f"modules/{source}"), **library("b", "", f"modules/{target}"),
        f"modules/{source}/a/a.hpp": '#include "b.hpp"\n', f"modules/{target}/b/b.hpp": "\n",
    }


def test_upward_dependency_names_both_tiers():
    """Reports a low module that includes a high one."""
    (finding,) = found(UpwardDependencyRule(), _contents("low", "high"))
    assert finding.message == "a (low) -> b (high)"


def test_upward_dependency_allows_the_way_down():
    """Reports nothing for a high module that includes a low one."""
    assert found(UpwardDependencyRule(), _contents("high", "low")) == []
