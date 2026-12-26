# test_csv_export.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the flat tables."""

from __future__ import annotations

import csv
import io

import pytest

from sushicore.hardware_report.analyse.csv_export import csv_tables
from sushicore.hardware_report.analyse.diagnosis import diagnose

from ..sample_report import device, fleet, row, run

pytestmark = pytest.mark.small


def _tables(sample) -> dict[str, list[dict[str, str]]]:
    """Returns the rows of each table by its file name."""
    texts = csv_tables(sample, diagnose(sample))
    return {name: list(csv.DictReader(io.StringIO(text))) for name, text in texts.items()}


def test_a_row_carries_its_device_and_its_judgement():
    """Puts what a spreadsheet filters by on every line."""
    sample = fleet(device(run(row(seconds=(2.0, 2.0)))))
    line = _tables(sample)["measurements.csv"][0]
    assert (line["device"], line["operation"], line["size"], line["share_of_ceiling"], line["limit"]) \
        == ("Alpha", "Dot", "1024", "0.5", "compute")


def test_an_unknown_value_is_an_empty_cell():
    """Leaves the share of a row without a cost empty, not zero."""
    line = _tables(fleet(device(run(row(cost=None)))))["measurements.csv"][0]
    assert (line["share_of_ceiling"], line["operations"]) == ("", "")


def test_a_fact_that_is_a_list_is_one_cell():
    """Writes the values one after another."""
    lines = _tables(fleet(device(facts={"sub_group_sizes": (8, 16)})))["devices.csv"]
    assert (lines[0]["fact"], lines[0]["value"]) == ("sub_group_sizes", "8 16")
