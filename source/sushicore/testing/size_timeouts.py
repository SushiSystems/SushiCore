# size_timeouts.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Gives each test size its timeout and the timeout of a CTest run that selects sizes by label."""

from __future__ import annotations

import re
from collections.abc import Mapping
from types import MappingProxyType

from .labels import K_EVERY_SIZE, TestLabel

#: The seconds a test of each size may run before CTest stops it, as `testing` sets them.
K_SIZE_TIMEOUTS: Mapping[TestLabel, int] = MappingProxyType({
    TestLabel.SMALL: 1,
    TestLabel.MEDIUM: 10,
    TestLabel.LARGE: 120,
})


def timeout_of_labels(label_regex: str | None) -> int:
    """Returns the CTest ``--timeout`` of a run whose ``-L`` pattern is *label_regex*.

    The pattern is matched against each size's label as ``ctest -L`` matches it; the run takes the
    largest timeout among the sizes it selects, and the largest of all when it selects none by size.
    """
    pattern = re.compile(label_regex or "")
    selected = [K_SIZE_TIMEOUTS[size] for size in K_EVERY_SIZE if pattern.search(size.value)]
    return max(selected or K_SIZE_TIMEOUTS.values())
