# test_row_codec.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that a row survives the way to JSON and back."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.errors import ReportFormatError
from sushicore.hardware_report.record import row_codec
from sushicore.hardware_report.record.json_fields import JsonFields
from sushicore.hardware_report.record.model import Characteristic, Cost, Device, Skip

from ..sample_report import row

pytestmark = pytest.mark.small


@pytest.mark.parametrize(("kind", "keys", "value"), [
    ("measurement", row_codec.K_MEASUREMENT_KEYS, row(cost=Cost(1.0, 2.0, 3.0), variants=("tiled",))),
    ("measurement", row_codec.K_MEASUREMENT_KEYS,
     row(cost=None, matrix_unit=True, full_speed=False)),
    ("skip", row_codec.K_SKIP_KEYS, Skip("Dot", "FLOAT64", "no fp64")),
    ("characteristic", row_codec.K_CHARACTERISTIC_KEYS, Characteristic("launch", "s", 1e-5)),
    ("characteristic", row_codec.K_CHARACTERISTIC_KEYS,
     Characteristic("read_bandwidth", "B/s", 1e9, size=4096, samples=(1.0, 2.0))),
    ("device", row_codec.K_DEVICE_KEYS,
     Device(1, "Alpha", {"SELECTOR": "x:1"}, {"is_cpu": False, "sub_group_sizes": (8, 16)})),
])
def test_a_value_comes_back_as_it_was(kind, keys, value):
    """Writes a value and reads the same one."""
    written = getattr(row_codec, f"{kind}_to_json")(value)
    assert getattr(row_codec, f"{kind}_from_json")(JsonFields(written, kind, keys)) == value


def test_a_row_that_says_nothing_of_the_speed_counts_as_full():
    """Reads a row of a program that did not look at the device's speed."""
    written = row_codec.measurement_to_json(row(full_speed=False))
    del written["full_speed"]
    fields = JsonFields(written, "row", row_codec.K_MEASUREMENT_KEYS)
    assert row_codec.measurement_from_json(fields).full_speed


def test_a_row_that_says_nothing_of_matrix_units_used_none():
    """Reads a row written before the member existed."""
    written = row_codec.measurement_to_json(row(matrix_unit=True))
    del written["matrix_unit"]
    fields = JsonFields(written, "row", row_codec.K_MEASUREMENT_KEYS)
    assert row_codec.measurement_from_json(fields) == row()


def test_a_row_without_a_sample_is_refused():
    """Raises, since no time can be read from it."""
    written = {**row_codec.measurement_to_json(row()), "wall_s": []}
    with pytest.raises(ReportFormatError, match="holds no sample"):
        row_codec.measurement_from_json(JsonFields(written, "row", row_codec.K_MEASUREMENT_KEYS))


def test_a_fact_that_is_an_object_is_refused():
    """Raises with the name of the fact."""
    written = {"index": 0, "name": "Alpha", "selection": {}, "facts": {"odd": {"a": 1}}}
    with pytest.raises(ReportFormatError, match="'odd'"):
        row_codec.device_from_json(JsonFields(written, "device", row_codec.K_DEVICE_KEYS))
