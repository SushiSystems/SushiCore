# test_filtered_run.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests running the shards of a tree under a filter of the caller."""

import json
from pathlib import Path

import pytest

from sushicore.console_memory import RecordingConsole
from sushicore.files_memory import MemoryFiles
from sushicore.profile import ModuleProfile
from sushicore.testing.filtered_run import run_filtered_shards
from sushicore.testing.labels import TestLabel, select_labels
from sushicore.testing.module_tests import ModuleTests
from sushicore.testing.program_cases import K_FORMAT_VERSION, suites_file
from sushicore.testing.result_files import failed_tests

pytestmark = pytest.mark.small

K_TREE = Path("/repo/build")
K_JUNIT = K_TREE / "Testing" / "junit.xml"


def _shard(name, size, index, count, labels, timeout, filter_text=None):
    filter_text = filter_text or f"{size.title()}_*"
    return (f'add_test([=[core.{name}]=] "/repo/build/core" "--gtest_filter={filter_text}")\n'
            f'set_tests_properties([=[core.{name}]=] PROPERTIES ENVIRONMENT '
            f'"GTEST_TOTAL_SHARDS={count};GTEST_SHARD_INDEX={index}" LABELS "{labels}" TIMEOUT "{timeout}")\n')


K_FILE = (_shard("small_shard_0of2", "small", 0, 2, "small", 60) + _shard("small_shard_1of2", "small", 1, 2, "small", 60)
          + _shard("medium_shard_0of1", "medium", 0, 1, "medium", 300)
          + _shard("small_quarantined", "small", 0, 1, "small;quarantined", 30, "Small_Flaky.*"))


class _Programs:
    def __init__(self, failing=()):
        self.calls = []
        self.failing = failing

    def __call__(self, program, arguments, *, env=None, timeout=None):
        self.calls.append((program, arguments, env, timeout))
        return 1 if any(name in arguments[0] for name in self.failing) else 0


def _run(programs, user_filter, jobs=2, repeat=0, seed=None):
    files = MemoryFiles({K_TREE / "CTestTestfile.cmake": K_FILE})
    profile = ModuleProfile(name="core", program="co", env_prefix="CO", root_marker="m")
    module = ModuleTests(profile=profile, project_root=lambda: Path("/repo"), console=RecordingConsole,
                         build_tree=lambda: K_TREE, run_ctest=None, run=None, run_program=programs)
    code = run_filtered_shards(module, K_TREE, select_labels(None), user_filter, jobs=jobs,
                               repeat=repeat, shuffle_seed=seed, junit=K_JUNIT, files=files)
    return code, files


def test_each_selected_shard_runs_with_its_size_kept_in_the_users_filter_and_its_variables_and_timeout():
    programs = _Programs()
    assert _run(programs, "Small_Rect.*")[0] == 0
    assert sorted((call[2]["GTEST_SHARD_INDEX"], call[3]) for call in programs.calls) == [("0", 60.0), ("1", 60.0)]
    assert all(call[1][0] == "--gtest_filter=Small_Rect.*" and call[0] == "core" for call in programs.calls)
    assert all(call[1][-1].startswith("--gtest_output=xml:") and "small_shard" in call[1][-1]
               for call in programs.calls)


def test_a_shard_of_another_size_than_the_filter_names_is_not_run_and_quarantined_ones_are_left_out():
    programs = _Programs()
    _run(programs, "Medium_*")
    assert [call[2]["GTEST_TOTAL_SHARDS"] for call in programs.calls] == ["1"]
    assert programs.calls[0][3] == 300.0


def test_regression_a_filter_too_long_for_a_command_line_reaches_the_program_through_a_file():
    """Windows starts no command over 32767 characters, which read as a missing executable."""
    programs = _Programs()
    many = ":".join(f"Small_Suite{index:05d}.*" for index in range(2000))
    code, files = _run(programs, many)
    arguments = programs.calls[0][1]
    assert code == 0 and sum(len(argument) for argument in arguments) < 1000
    flag_file = Path(arguments[0].removeprefix("--gtest_flagfile="))
    assert files.read_text(flag_file) == f"--gtest_filter={many}\n"


def test_a_filter_that_matches_no_shard_runs_nothing_and_passes():
    programs = _Programs()
    assert _run(programs, "Large_*")[0] == 0 and programs.calls == []


def test_a_failed_shard_fails_the_run_and_is_named_failed_in_the_junit_file():
    code, files = _run(_Programs(failing=("Small_",)), "Small_*")
    assert code == 1 and sorted(failed_tests(files.read_text(K_JUNIT))) == [
        "core.small_shard_0of2", "core.small_shard_1of2"]


def test_the_shuffle_seed_and_the_repeat_reach_the_program():
    programs = _Programs()
    _run(programs, "Small_*", jobs=1, repeat=3, seed=7)
    assert programs.calls[0][2]["GTEST_RANDOM_SEED"] == "7" and "--gtest_repeat=3" in programs.calls[0][1]


def test_shards_that_need_an_accelerator_run_in_turn_in_their_registered_order():
    text = "".join(_shard(f"large_shard_{index}of4", "large", index, 4, "large", 120) for index in range(4))
    text = text.replace('TIMEOUT "120"', 'TIMEOUT "120" RESOURCE_GROUPS "gpus:1"')
    files = MemoryFiles({K_TREE / "CTestTestfile.cmake": text})
    order = []

    def program(name, arguments, *, env=None, timeout=None):
        order.append(env["GTEST_SHARD_INDEX"])
        return 0

    profile = ModuleProfile(name="core", program="co", env_prefix="CO", root_marker="m")
    module = ModuleTests(profile=profile, project_root=lambda: Path("/repo"), console=RecordingConsole,
                         build_tree=lambda: K_TREE, run_ctest=None, run=None, run_program=program)
    code = run_filtered_shards(module, K_TREE, select_labels([TestLabel.LARGE]), "Large_*", jobs=4,
                               repeat=0, shuffle_seed=None, junit=K_JUNIT, files=files)
    assert (code, order) == (0, ["0", "1", "2", "3"])


def _run_with_listing(programs, user_filter, suites, built=None, small_filter="Small_*"):
    """Run two programs, ``core`` and ``json``, whose small shards listed *suites* by program at time 5.

    *built* gives the time of an executable that is not 5. The small shards register *small_filter*,
    which a real build writes as ``Small_*:*/Small_*``.
    """
    registered = K_FILE.replace('--gtest_filter=Small_*"', f'--gtest_filter={small_filter}"')
    text = registered + registered.replace("core.", "json.").replace("/repo/build/core", "/repo/build/json")
    groups = [{"program": program, "size_filter": small_filter, "built": 5, "suites": held}
              for program, held in suites.items()]
    files = MemoryFiles({K_TREE / "CTestTestfile.cmake": text,
                         suites_file(K_TREE): json.dumps({"format_version": K_FORMAT_VERSION, "groups": groups})},
                        {K_TREE / name: at for name, at in {"core": 5, "json": 5, **(built or {})}.items()})
    profile = ModuleProfile(name="core", program="co", env_prefix="CO", root_marker="m")
    module = ModuleTests(profile=profile, project_root=lambda: Path("/repo"), console=RecordingConsole,
                         build_tree=lambda: K_TREE, run_ctest=None, run=None, run_program=programs)
    return run_filtered_shards(module, K_TREE, select_labels([TestLabel.SMALL]), user_filter, jobs=2, repeat=0,
                               shuffle_seed=None, junit=K_JUNIT, files=files)


def test_a_filter_skips_a_program_whose_listed_suites_it_cannot_reach():
    programs = _Programs()
    assert _run_with_listing(programs, "Small_Json*", {"json": ["Small_Json"], "core": ["Small_Rect"]}) == 0
    assert {call[0] for call in programs.calls} == {"json"}


@pytest.mark.parametrize("user_filter, suites", [
    ("Small_Json*", {}),
    ("Small_Json*", {"core": ["Small_Rect"]}),
    ("Small_Json*", {"json": ["Small_Tree"], "core": ["Small_Rect"]}),
    ("Small_New.*:Small_Tree.*", {"json": ["Small_Tree"], "core": ["Small_Rect"]}),
])
def test_a_pattern_that_reaches_no_listed_suite_starts_every_program(user_filter, suites):
    """A suite of a DLL, or of a device found since, joins a program whose own file is unchanged."""
    programs = _Programs()
    assert _run_with_listing(programs, user_filter, suites) == 0
    assert {call[0] for call in programs.calls} == {"core", "json"}


def test_a_program_built_again_starts_alone_when_the_filter_reaches_the_suites_it_had():
    programs = _Programs()
    _run_with_listing(programs, "Small_Json*", {"json": ["Small_Json"], "core": ["Small_Rect"]}, {"json": 20})
    assert {call[0] for call in programs.calls} == {"json"}


def test_the_suites_of_one_size_say_nothing_of_another():
    """A program was skipped for its medium cases when the last run had listed its small ones alone."""
    files = MemoryFiles({K_TREE / "CTestTestfile.cmake": K_FILE, suites_file(K_TREE): json.dumps(
        {"format_version": K_FORMAT_VERSION, "groups": [
            {"program": "core", "size_filter": "Small_*", "built": 5, "suites": ["Small_Rect"]}]})},
        {K_TREE / "core": 5})
    programs = _Programs()
    profile = ModuleProfile(name="core", program="co", env_prefix="CO", root_marker="m")
    module = ModuleTests(profile=profile, project_root=lambda: Path("/repo"), console=RecordingConsole,
                         build_tree=lambda: K_TREE, run_ctest=None, run=None, run_program=programs)
    run_filtered_shards(module, K_TREE, select_labels([TestLabel.MEDIUM]), "Medium_Mesh.*", jobs=1,
                        repeat=0, shuffle_seed=None, junit=K_JUNIT, files=files)
    assert [call[1][0] for call in programs.calls] == ["--gtest_filter=Medium_Mesh.*"]


@pytest.mark.parametrize("user_filter, launched", [
    ("Grid/Small_Json.*", {"json"}),
    ("Small_Json.*", {"json"}),
    ("*/Small_Json.*", {"core", "json"}),
])
def test_a_parametrised_suite_is_reached_by_its_instantiation_prefix_and_by_its_suite_name(user_filter, launched):
    programs = _Programs()
    _run_with_listing(programs, user_filter, {"json": ["Grid/Small_Json"], "core": ["Small_Rect"]},
                      small_filter="Small_*:*/Small_*")
    assert {call[0] for call in programs.calls} == launched


@pytest.mark.parametrize("built", [{"core": 20}, {"core": None}])
def test_a_program_built_again_or_of_unknown_time_is_kept_whatever_the_filter(built):
    programs = _Programs()
    _run_with_listing(programs, "Small_Json*", {"json": ["Small_Json"], "core": ["Small_Rect"]}, built)
    assert {call[0] for call in programs.calls} == {"core", "json"}
