# test_program_cases.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which suites a run lists for each program, and which programs a filter can reach by them."""

import json
from pathlib import Path

import pytest

from sushicore.files_memory import MemoryFiles
from sushicore.testing.program_cases import (
    executable_modified_time,
    listed_suites,
    may_hold_a_case,
    record_suites,
    suites_file,
)

pytestmark = pytest.mark.small

K_TREE = Path("/repo/build")
K_RESULTS = K_TREE / "test_results" / "gtest"


def _shard(name, program, size_filter):
    """Return the registration of the shard *name* that runs *program* under *size_filter*."""
    return (f'add_test([=[{name}]=] "/repo/build/{program}" "--gtest_filter={size_filter}")\n'
            f'set_tests_properties([=[{name}]=] PROPERTIES ENVIRONMENT '
            f'"GTEST_TOTAL_SHARDS=2;GTEST_SHARD_INDEX=0" LABELS "small" TIMEOUT "1")\n')


#: Two shards of the small cases of ``core``, one of its medium cases and one of the program ``json``.
K_REGISTRY = (_shard("core.small_shard_0of2", "core", "Small_*") + _shard("core.small_shard_1of2", "core", "Small_*")
              + _shard("core.medium_shard_0of1", "core", "Medium_*") + _shard("json.small_shard_0of1", "json", "Small_*"))


def _tree(**built):
    """Return the files of the tree, each program built at the time given for it."""
    return MemoryFiles({K_TREE / "CTestTestfile.cmake": K_REGISTRY},
                       {K_TREE / name: at for name, at in built.items()})


def _run(files, **suites):
    """Record a run whose shards, ``core.small_shard_0of2`` as ``core__small_shard_0of2``, held *suites*."""
    for path in files.children(K_RESULTS):
        files.remove(path)
    for shard, held in suites.items():
        cases = "".join(f'<testcase classname="{suite}" name="Case"/>' for suite in held)
        files.write_text(K_RESULTS / (shard.replace("__", ".") + ".xml"), f"<testsuites>{cases}</testsuites>")
    record_suites(K_TREE, K_RESULTS, files)


def test_a_group_lists_the_suites_of_all_its_shards_and_the_parts_of_their_names():
    files = _tree(core=5, json=5)
    _run(files, core__small_shard_0of2=["Small_Rect"], core__small_shard_1of2=["Grid/Small_Line"])
    assert listed_suites(K_TREE, files) == {
        ("core", "Small_*"): frozenset({"Small_Rect", "Grid/Small_Line", "Grid", "Small_Line"})}


def test_a_group_with_a_shard_that_left_no_result_is_not_listed():
    """A shard that crashed held suites the listing would leave out, and a filter would skip them."""
    files = _tree(core=5, json=5)
    _run(files, core__small_shard_0of2=["Small_Rect"])
    assert listed_suites(K_TREE, files) == {}


def test_a_run_of_other_sizes_or_programs_keeps_what_an_earlier_run_listed():
    """The listing held the last run alone, so a small run hid every medium suite from the next filter."""
    files = _tree(core=5, json=5)
    _run(files, core__medium_shard_0of1=["Medium_Mesh"])
    _run(files, json__small_shard_0of1=["Small_Json"])
    assert listed_suites(K_TREE, files) == {("core", "Medium_*"): frozenset({"Medium_Mesh"}),
                                            ("json", "Small_*"): frozenset({"Small_Json"})}


def test_a_program_built_again_loses_its_entry_whatever_was_listed_later():
    files = _tree(core=5, json=5)
    _run(files, core__medium_shard_0of1=["Medium_Mesh"])
    files.modified_times[K_TREE / "core"] = 7
    _run(files, json__small_shard_0of1=["Small_Json"])
    assert set(listed_suites(K_TREE, files)) == {("json", "Small_*")}


def test_a_program_with_no_known_time_is_not_listed():
    files = _tree(json=5)
    _run(files, core__medium_shard_0of1=["Medium_Mesh"])
    assert listed_suites(K_TREE, files) == {}


@pytest.mark.parametrize("listing", [
    "not json", "[1, 2]", '{"format_version": 1}',
    '{"format_version": 1, "groups": [{"program": "core", "size_filter": "Small_*"}]}',
    '{"format_version": 1, "groups": [{"program": "core", "size_filter": "Small_*", "built": 5, "suites": 3}]}', json.dumps({"format_version": 2, "groups": []}),
])
def test_a_listing_that_cannot_be_read_or_has_another_version_gives_no_entry(listing):
    files = _tree(core=5, json=5)
    files.write_text(suites_file(K_TREE), listing)
    assert listed_suites(K_TREE, files) == {}


def test_a_program_with_unknown_suites_may_hold_any_case():
    assert may_hold_a_case(None, "Small_Json.*") and may_hold_a_case(frozenset(), "Small_Json.*")


@pytest.mark.parametrize("user_filter, expected", [
    ("Small_Json.*", True),
    ("Small_Rect.*", False),
    ("*", True),
])
def test_a_program_may_hold_a_case_only_when_the_filter_can_reach_one_of_its_suites(user_filter, expected):
    assert may_hold_a_case(frozenset({"Small_Json"}), user_filter) is expected


def test_the_modified_time_falls_back_to_the_path_with_exe_and_is_none_when_neither_is_known():
    path = Path("/repo/build/core")
    assert executable_modified_time(MemoryFiles({}, {path.with_name("core.exe"): 7.0}), path) == 7.0
    assert executable_modified_time(MemoryFiles({}, {path: 3.0}), path) == 3.0
    assert executable_modified_time(MemoryFiles({}), path) is None
