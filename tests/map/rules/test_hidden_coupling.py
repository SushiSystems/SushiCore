# test_hidden_coupling.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the rule for modules that change together."""

from __future__ import annotations

import pytest

from sushicore.map.rules.hidden_coupling import HiddenCouplingRule

from .rule_sample import found, library


pytestmark = pytest.mark.small


K_BOTH = frozenset({"modules/a/a.hpp", "modules/b/b.hpp"})


def _contents(include: str = "") -> dict[str, str]:
    """Returns modules `a` and `b`, the header of `a` holding the line *include*."""
    return {
        **library("a"), **library("b"), "modules/a/a.hpp": f"{include}\n", "modules/b/b.hpp": "\n"
    }


def test_hidden_coupling_reports_a_pair_committed_together():
    """Reports two modules that eight commits changed together."""
    (finding,) = found(HiddenCouplingRule(), _contents(), [K_BOTH] * 8)
    assert finding.message == "a and b: 8 commits changed both, 100% of the quieter one's"


def test_hidden_coupling_leaves_out_a_pair_with_a_dependency():
    """Reports nothing when the code already shows why they change together."""
    assert found(HiddenCouplingRule(), _contents('#include "b.hpp"'), [K_BOTH] * 8) == []


def test_hidden_coupling_needs_more_than_a_few_commits():
    """Reports nothing for a pair that seven commits changed."""
    assert found(HiddenCouplingRule(), _contents(), [K_BOTH] * 7) == []
