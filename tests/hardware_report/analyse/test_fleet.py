# test_fleet.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests how the devices of several reports stand side by side."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.analyse.fleet import fleet_of

from ..sample_report import device, fleet, report, row, run

pytestmark = pytest.mark.small


def test_devices_of_one_name_are_told_apart():
    """Adds the label, or else the version of the suite, and at last a number."""
    reports = [report(device(), label="desk"), report(device()), report(device()),
               report(device(name="Beta"))]
    assert [one.label for one in fleet_of(reports).devices] == [
        "Alpha (desk)", "Alpha (1.0.0)", "Alpha (1.0.0) #2", "Beta"]


def test_the_rows_of_a_kernel_go_from_small_to_large():
    """Groups by program, operation and element type."""
    runs = (run(row(size=64), row(size=8), row(dtype="FLOAT64")), run(row(size=9), program="gemm"))
    kernels = fleet(device(*runs)).devices[0].kernels()
    assert {str(kernel): [judged.row.name.size for judged in judged_rows]
            for kernel, judged_rows in kernels.items()} == {
        "Dot FLOAT32 (level1)": [8, 64], "Dot FLOAT64 (level1)": [1024], "Dot FLOAT32 (gemm)": [9]}
