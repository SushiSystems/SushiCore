# test_memory_need.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The memory to find free counts what edges may still take, less what they hold already."""

from __future__ import annotations

import pytest

from sushicore.edge_memory import HeldMemory
from sushicore.memory_need import K_OUTGROWN, K_OVERLAP, growth_left, memory_need

pytestmark = pytest.mark.small


@pytest.mark.parametrize(("reserved", "held", "expected"), [
    pytest.param(3000, None, 3000, id="nothing is known of it"),
    pytest.param(3000, HeldMemory(1200, 1200), 1800, id="on its way to its peak"),
    pytest.param(3000, HeldMemory(200, 3000), 2800, id="past its peak, which it may reach again"),
    pytest.param(3000, HeldMemory(3000, 3000), 0, id="at its peak"),
    pytest.param(1000, HeldMemory(2000, 2000), int(K_OUTGROWN * 2000) - 2000, id="over its reservation"),
])
def test_an_edge_may_still_take_what_it_is_expected_to_reach_less_what_it_holds(reserved, held, expected):
    assert growth_left(reserved, held) == expected


def test_the_need_of_one_edge_is_its_growth():
    assert memory_need([3000]) == 3000


def test_the_need_counts_the_largest_growth_in_full_and_the_others_in_part():
    assert memory_need([1000, 4000, 500]) == 4000 + int(K_OVERLAP * 1500)


def test_nothing_left_to_take_needs_no_memory():
    assert memory_need([]) == 0
