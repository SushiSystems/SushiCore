# test_slow_device.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what is said of the rows a device slowed down in."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.analyse.rules.slow_device import SlowDeviceRule

from ...sample_report import device, fleet, row, run

pytestmark = pytest.mark.small


def test_the_rows_left_out_are_counted_and_named():
    """Names the first three and counts the rest."""
    slow = [row("Dot", size=size, full_speed=False) for size in (1, 2, 3, 4)]
    (found,) = SlowDeviceRule().find(fleet(device(run(row("Axpy"), *slow))))
    assert found.message == (
        "4 of 5 rows are left out, the device ran below its best speed: Dot FLOAT32 1, "
        "Dot FLOAT32 2, Dot FLOAT32 3 and 1 more")


def test_a_device_at_full_speed_is_not_mentioned():
    """Finds nothing where every row kept the speed."""
    assert list(SlowDeviceRule().find(fleet(device(run(row()))))) == []
