# test_many_launches.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which operations count as held back by their launches."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.analyse.rules.many_launches import ManyLaunchesRule

from ...sample_report import device, fleet, row, run

pytestmark = pytest.mark.small


@pytest.mark.parametrize(("dispatches", "seconds", "count"), [
    (8, 1e-4, 1), (8, 1e-3, 0), (1, 1.1e-5, 0),
])
def test_an_operation_of_many_short_kernels_is_named(dispatches, seconds, count):
    """Needs several launches that take half of the time; one launch has nothing to merge."""
    sample = fleet(device(run(row(dispatches=dispatches, seconds=(seconds,) * 3))))
    assert len(list(ManyLaunchesRule().find(sample))) == count
