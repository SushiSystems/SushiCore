# test_lost_measurement.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the rule for what a collection could not measure."""

from __future__ import annotations

import dataclasses

import pytest

from sushicore.hardware_report.analyse.fleet import fleet_of
from sushicore.hardware_report.analyse.rules.lost_measurement import LostMeasurementRule

from ...sample_report import device, report

pytestmark = pytest.mark.small


def test_each_problem_of_a_collection_is_shown():
    """Names the machine by its label."""
    sample = dataclasses.replace(report(device(), label="desk"), problems=("no latency", "a twin"))
    assert [(found.device, found.message) for found in LostMeasurementRule().find(fleet_of([sample]))] \
        == [("desk", "no latency"), ("desk", "a twin")]
