# test_unmeasured_adapter.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which display adapters count as unreached."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.analyse.fleet import fleet_of
from sushicore.hardware_report.analyse.rules.unmeasured_adapter import UnmeasuredAdapterRule
from sushicore.hardware_report.record.model import Device, DisplayAdapter, Machine

from ...sample_report import device, report

pytestmark = pytest.mark.small

K_MACHINE = Machine("Windows", "10", adapters=(
    DisplayAdapter("Alpha", "10de"), DisplayAdapter("Beta", "1002"), DisplayAdapter("Remote screen")))


def _names(*facts: dict) -> list[str]:
    """Returns the adapters found when the measured devices state *facts*."""
    devices = [device(facts=stated) for stated in facts]
    found = UnmeasuredAdapterRule().find(fleet_of([report(*devices, machine=K_MACHINE)]))
    return [finding.device for finding in found]


def test_an_adapter_no_device_stands_for_is_found():
    """Matches by maker and passes over a virtual adapter."""
    assert _names({"vendor_id": 0x10DE}) == ["Beta"]


def test_an_adapter_the_person_left_out_is_no_trouble():
    """Counts a device the programs saw and were not asked to measure."""
    left_out = Device(1, "Beta", facts={"vendor_id": 0x1002})
    partial = report(device(facts={"vendor_id": 0x10DE}), machine=K_MACHINE, unselected=(left_out,))
    assert list(UnmeasuredAdapterRule().find(fleet_of([partial]))) == []


def test_a_processor_of_the_same_maker_does_not_stand_for_an_adapter():
    """Counts devices that are not the CPU."""
    assert _names({"vendor_id": 0x10DE}, {"vendor_id": 0x1002, "is_cpu": True}) == ["Beta"]
