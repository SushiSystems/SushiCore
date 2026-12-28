# test_strong_groups.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the search for groups that reach each other."""

from __future__ import annotations

import pytest

from sushicore.map.strong_groups import strong_groups


pytestmark = pytest.mark.small


def test_strong_groups_separates_a_circle_from_what_it_leads_to():
    """Returns the circle as one group and the node after it alone."""
    groups = strong_groups({"a": ["b"], "b": ["c"], "c": ["a", "d"]})
    assert sorted(sorted(group) for group in groups) == [["a", "b", "c"], ["d"]]
