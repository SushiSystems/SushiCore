# test_battery_power.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which machines count as running on a battery."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.analyse.fleet import fleet_of
from sushicore.hardware_report.analyse.rules.battery_power import BatteryPowerRule
from sushicore.hardware_report.record.model import Machine

from ...sample_report import device, report

pytestmark = pytest.mark.small


@pytest.mark.parametrize(("on_battery", "count"), [(True, 1), (False, 0), (None, 0)])
def test_only_a_battery_in_use_is_named(on_battery, count):
    """Passes over a charged laptop and a machine without a battery."""
    sample = report(device(), machine=Machine("Linux", "6.1", on_battery=on_battery))
    assert len(list(BatteryPowerRule().find(fleet_of([sample])))) == count
