# test_ninja_log.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Which records of a `.ninja_log` belong to the build that ran after a mark."""

import pytest

from sushicore.ninja_log import NinjaLogMark, mark_ninja_log, records_since


def _write_log(folder, *records: str) -> None:
    """Write a log of *records* into *folder*, over the one that is there."""
    folder.joinpath(".ninja_log").write_text("\n".join(["# ninja log v7", *records, ""]))


@pytest.mark.medium
def test_records_a_build_appends_are_the_ones_since_the_mark(tmp_path):
    _write_log(tmp_path, "0\t10\t1\ta.obj\taa")
    mark = mark_ninja_log(tmp_path)
    _write_log(tmp_path, "0\t10\t1\ta.obj\taa", "0\t20\t2\ta.obj\taa")
    assert records_since(tmp_path, mark) == ["0\t20\t2\ta.obj\taa"]


@pytest.mark.medium
def test_records_are_found_in_a_log_ninja_rewrote_shorter_than_it_was(tmp_path):
    """Checks a run that dropped the older records of each output before it added its own."""
    _write_log(tmp_path, *(f"0\t{end}\t{end}\ta.obj\taa" for end in range(10, 50)))
    mark = mark_ninja_log(tmp_path)
    _write_log(tmp_path, "0\t49\t49\ta.obj\taa", "0\t60\t60\tb.obj\tbb")
    assert records_since(tmp_path, mark) == ["0\t60\t60\tb.obj\tbb"]


@pytest.mark.medium
def test_a_tree_without_a_log_has_an_empty_mark_and_no_records(tmp_path):
    assert mark_ninja_log(tmp_path) == NinjaLogMark()
    assert records_since(tmp_path, NinjaLogMark()) == []
