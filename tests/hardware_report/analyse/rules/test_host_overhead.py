# test_host_overhead.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which operations count as waiting for the host."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.analyse.rules.host_overhead import HostOverheadRule

from ...sample_report import device, fleet, row, run

pytestmark = pytest.mark.small


def _found(*rows) -> list[str]:
    """Returns the messages of the rule over *rows*."""
    return [finding.message for finding in HostOverheadRule().find(fleet(device(run(*rows))))]


def test_an_operation_mostly_off_the_device_is_named():
    """States the part the device works."""
    assert _found(row(seconds=(1e-3,) * 3, wall=(4e-3,) * 3)) == [
        "the device works 25% of the 4 ms at size 1024"]


def test_only_the_largest_size_counts():
    """Leaves an operation alone whose large rows keep the device busy."""
    small = row(size=8, seconds=(1e-3,) * 3, wall=(9e-3,) * 3)
    assert _found(small, row(size=64)) == []
