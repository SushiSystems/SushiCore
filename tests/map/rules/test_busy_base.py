# test_busy_base.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the rule for much used modules that keep changing."""

from __future__ import annotations

import pytest

from sushicore.map.rules.busy_base import BusyBaseRule

from .rule_sample import found, library


pytestmark = pytest.mark.small


def _contents() -> dict[str, str]:
    """Returns a module `base` that eight others include."""
    contents = library("base") | {"modules/base/base.hpp": "\n"}
    for i in range(8):
        contents |= library(f"u{i}") | {f"modules/u{i}/u{i}.cpp": '#include "base.hpp"\n'}
    return contents


def test_busy_base_reports_a_much_used_module_that_changes_often():
    """Reports the base that ten commits changed."""
    (finding,) = found(BusyBaseRule(), _contents(), [frozenset({"modules/base/base.hpp"})] * 10)
    assert finding.message == "base: 8 modules use it, 10 recent commits changed it"


def test_busy_base_leaves_out_a_quiet_one():
    """Reports nothing for a base that nine commits changed."""
    assert found(BusyBaseRule(), _contents(), [frozenset({"modules/base/base.hpp"})] * 9) == []
