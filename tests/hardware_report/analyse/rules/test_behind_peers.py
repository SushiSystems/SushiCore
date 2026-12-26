# test_behind_peers.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which kernels count as worse on one device than on another."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.analyse.rules.behind_peers import BehindPeersRule

from ...sample_report import device, fleet, row, run

pytestmark = pytest.mark.small


def _found(alpha_seconds: float, beta_seconds: float) -> list[tuple[str, str]]:
    """Returns the findings for one row timed on two devices of equal ceilings."""
    devices = [device(run(row(seconds=(seconds,) * 3)), name=name)
               for name, seconds in (("Alpha", alpha_seconds), ("Beta", beta_seconds))]
    return [(finding.device, finding.message) for finding in BehindPeersRule().find(fleet(*devices))]


def test_a_device_that_uses_its_ceiling_worse_is_named():
    """Says which peer does better and by how much."""
    assert _found(1.25, 5.0) == [
        ("Beta", "20% of its ceiling at size 1024, where Alpha reaches 80%")]


def test_two_devices_that_are_close_are_left_alone():
    """Finds nothing when one reaches more than half of the other's share."""
    assert _found(1.25, 2.0) == []
