# test_result_stream.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what is read from the lines of a program that ended well and of one that died."""

from __future__ import annotations

import json

import pytest

from sushicore.hardware_report.errors import ReportFormatError
from sushicore.hardware_report.record.model import RowName
from sushicore.hardware_report.record.result_stream import ResultStreamReader
from sushicore.hardware_report.record.row_codec import measurement_to_json

from ..sample_report import row

pytestmark = pytest.mark.small

K_HEADER = {"kind": "stream", "format": "sushi.bench_results", "format_version": 2,
            "program": "level1", "project": "acme", "project_version": "1.0.0", "build": "release"}
K_BEGIN = {"kind": "begin", "operation": "Axpy", "dtype": "FLOAT32", "size": 64}


def _lines(*values: dict, tail: str = "") -> str:
    """Returns the text of a stream that ends with *tail*."""
    return "".join(json.dumps(value) + "\n" for value in values) + tail


def _measured() -> dict:
    """Returns the line of one finished row."""
    return {"kind": "measurement", **measurement_to_json(row())}


def test_a_whole_stream_is_read():
    """Holds the rows, the skips and the end of the program."""
    skip = {"kind": "skip", "operation": "Dot", "dtype": "HALF", "reason": "no fp16"}
    stream = ResultStreamReader().read(_lines(K_HEADER, _measured(), skip, {"kind": "end"}))
    assert (stream.measurements, stream.skips[0].reason, stream.ended) == ((row(),), "no fp16", True)


def test_a_row_that_began_and_never_finished_is_named():
    """Tells which row the program died in."""
    stream = ResultStreamReader().read(_lines(K_HEADER, _measured(), K_BEGIN))
    assert (stream.unfinished, stream.ended) == (RowName("Axpy", "FLOAT32", 64), False)


def test_a_line_cut_short_costs_nothing_before_it():
    """Keeps the finished row and states the line that could not be read."""
    stream = ResultStreamReader().read(_lines(K_HEADER, _measured(), tail='{"kind":"measur'))
    assert len(stream.measurements) == 1
    assert [problem[:7] for problem in stream.problems] == ["line 3:"]


def test_a_stream_of_the_first_version_is_read():
    """Takes the rows of a program built before the version changed."""
    stream = ResultStreamReader().read(_lines({**K_HEADER, "format_version": 1}, _measured()))
    assert len(stream.measurements) == 1


def test_a_stream_of_another_version_is_refused():
    """Raises with both versions."""
    with pytest.raises(ReportFormatError, match="version 3, and this reader reads up to 2"):
        ResultStreamReader().read(_lines({**K_HEADER, "format_version": 3}))
