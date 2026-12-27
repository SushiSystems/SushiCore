# test_report_file.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that a report survives the way to its file and back."""

from __future__ import annotations

import json

import pytest

from sushicore.hardware_report.errors import ReportFormatError
from sushicore.hardware_report.record.model import (
    Cache, Device, DisplayAdapter, Machine, Processor, ProgramEnd, RowName, Skip,
)
from sushicore.hardware_report.record.report_file import read_report, write_report

from ..sample_report import device, report, row, run

pytestmark = pytest.mark.small

K_MACHINE = Machine(
    "Linux", "6.1", Processor("Acme One", "Acme", "x86_64", 6, 12, 4700, (Cache(1, 1024),), ("avx2",)),
    1 << 34, 5200, 2, (DisplayAdapter("Alpha", "10de", "2208", "1.2"),), False)
K_DEAD = run(row(), end=ProgramEnd.CRASHED, exit_code=-11, exit_meaning="SIGSEGV",
             skips=(Skip("Dot", "HALF", "no fp16"),), errors=("lost",),
             unfinished=RowName("Dot", "FLOAT64", 8), last_lines=("a", "b"))


def test_a_report_comes_back_as_it_was():
    """Writes a report with every member set and reads the same one."""
    whole = report(device(K_DEAD, facts={"sizes": (8, 16)}), machine=K_MACHINE, label="desk",
                   unselected=(Device(1, "Beta", {"SELECTOR": "y:0"}, {"vendor_id": 4098}),))
    assert read_report(write_report(whole)) == whole


def test_a_report_of_version_1_is_read():
    """Upgrades the version before, which knew no unselected device and no property of a program."""
    whole = report(device(run(row())), machine=K_MACHINE)
    document = {**json.loads(write_report(whole)), "format_version": 1}
    del document["unselected"]
    del document["devices"][0]["programs"][0]["characteristics"]
    assert read_report(json.dumps(document)) == whole


def test_each_row_takes_one_line():
    """Lets a person read the file and a diff show single rows."""
    text = write_report(report(device(run(row(), row(size=2048)))))
    assert sum('"wall_s"' in line for line in text.splitlines()) == 2


@pytest.mark.parametrize(("change", "message"), [
    ({"format": "other"}, "not a hardware report"),
    ({"format_version": 9}, "version 9, and this reader reads up to 2"),
    ({"extra": 1}, "unknown key 'extra'"),
])
def test_another_file_is_refused(change, message):
    """Raises with what is wrong."""
    document = {**json.loads(write_report(report())), **change}
    with pytest.raises(ReportFormatError, match=message):
        read_report(json.dumps(document))
