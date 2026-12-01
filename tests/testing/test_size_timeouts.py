# test_size_timeouts.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the timeout each size gets and the timeout of a run that selects sizes by label."""

import pytest

from sushicore.testing.size_timeouts import timeout_of_labels

pytestmark = pytest.mark.small


@pytest.mark.parametrize("label_regex, seconds", [
    ("^(small)$", 1),
    ("^(medium)$", 10),
    ("^(large)$", 120),
    ("^(small|medium)$", 10),
    ("^quarantined$", 120),
    (None, 120),
])
def test_timeout_of_labels_is_the_largest_timeout_of_the_selected_sizes(label_regex, seconds):
    assert timeout_of_labels(label_regex) == seconds
