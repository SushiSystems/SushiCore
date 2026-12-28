# test_cheap_cut.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the rule for single includes that pull in many modules."""

from __future__ import annotations

import pytest

from sushicore.map.rules.cheap_cut import CheapCutRule

from .rule_sample import found, library


pytestmark = pytest.mark.small


def _chain(length: int) -> dict[str, str]:
    """Returns `top`, which includes the first of *length* modules that each include the next."""
    contents = {**library("top"), "modules/top/top.cpp": '#include "m0.hpp"\n'}
    for i in range(length):
        contents |= library(f"m{i}") | {f"modules/m{i}/m{i}.hpp": f'#include "m{i + 1}.hpp"\n'}
    return contents


def test_cheap_cut_counts_the_modules_that_fall_away():
    """Reports the include whose removal frees its module of all six below it."""
    first = found(CheapCutRule(), _chain(6))[0]
    assert first.message == "top -> m0: without it 6 modules fall away"


def test_cheap_cut_leaves_out_a_module_reached_another_way():
    """Reports nothing about an include when a second path leads to the same modules."""
    contents = _chain(6) | library("side") | {
        "modules/side/side.hpp": '#include "m0.hpp"\n#include "m0.hpp"\n',
        "modules/top/more.cpp": '#include "side.hpp"\n#include "side.hpp"\n',
    }
    assert ("modules/top", "modules/m0") not in [f.modules for f in found(CheapCutRule(), contents)]
