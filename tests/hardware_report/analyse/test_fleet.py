# test_fleet.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests how the devices of several reports stand side by side."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.analyse.fleet import fleet_of
from sushicore.hardware_report.record.model import Characteristic

from ..sample_report import device, fleet, report, row, run

pytestmark = pytest.mark.small


def test_devices_of_one_name_are_told_apart():
    """Adds the label, or else the version of the suite, and at last a number."""
    reports = [report(device(), label="desk"), report(device()), report(device()),
               report(device(name="Beta"))]
    assert [one.label for one in fleet_of(reports).devices] == [
        "Alpha (desk)", "Alpha (1.0.0)", "Alpha (1.0.0) #2", "Beta"]


def test_a_row_the_device_slowed_down_in_is_kept_apart():
    """Leaves it out of the rows every rule compares."""
    found = fleet(device(run(row("Dot"), row("Axpy", full_speed=False)))).devices[0]
    assert ([kept.row.name.operation for kept in found.rows],
            [slow.row.name.operation for slow in found.slowed]) == (["Dot"], ["Axpy"])


def _at_rate(program: str, rate: float, order: int = 2048):
    """Returns a program of one row that saw products of *order* run at *rate*."""
    seen = Characteristic("product_rate", "FLOP/s", rate, "FLOAT32", order)
    return run(row(program), program=program, characteristics=(seen,))


def test_a_program_the_device_was_slow_for_throughout_is_kept_apart():
    """Compares the programs' product rates, since such a program marks no row itself."""
    found = fleet(device(_at_rate("fast", 10.0), _at_rate("shared", 5.0))).devices[0]
    assert ([kept.program for kept in found.rows],
            [slow.program for slow in found.slowed]) == (["fast"], ["shared"])


def test_products_of_another_order_say_nothing_about_a_program():
    """Compares a rate only with rates of the same order, since a small product runs slower."""
    found = fleet(device(_at_rate("fast", 10.0), _at_rate("small", 5.0, order=512))).devices[0]
    assert found.slowed == ()


def test_the_rows_of_a_kernel_go_from_small_to_large():
    """Groups by program, operation and element type."""
    runs = (run(row(size=64), row(size=8), row(dtype="FLOAT64")), run(row(size=9), program="gemm"))
    kernels = fleet(device(*runs)).devices[0].kernels()
    assert {str(kernel): [judged.row.name.size for judged in judged_rows]
            for kernel, judged_rows in kernels.items()} == {
        "Dot FLOAT32 (level1)": [8, 64], "Dot FLOAT64 (level1)": [1024], "Dot FLOAT32 (gemm)": [9]}
