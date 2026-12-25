# test_start_check.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that a program Windows cannot load is found with one start of it."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.console_memory import RecordingConsole
from sushicore.files_memory import MemoryFiles
from sushicore.loader_errors import ProgramStartError
from sushicore.proc_memory import RecordingRunner
from sushicore.testing.start_check import require_programs_start

K_TREE = Path("/repo/build")
K_MISSING_LIBRARY = 0xC0000135


def _test(name: str, program: str) -> str:
    """Return the CTest line that registers *name* over *program*."""
    return f'add_test([=[{name}]=] "/repo/build/{program}.exe" "--gtest_filter=Small_*")\n'


K_FILES = {K_TREE / "CTestTestfile.cmake": _test("core.small_shard_0of1", "core")
           + _test("graph.small_shard_0of2", "graph") + _test("graph.small_shard_1of2", "graph")
           + _test("package_check", "install")}


def _started(runner: RecordingRunner, platform: str = "win32") -> list[str]:
    """Check the tree through *runner* and return the programs it started."""
    require_programs_start(K_TREE, {"PATH": "p"}, platform=platform, files=MemoryFiles(K_FILES),
                           runner=runner)
    return [Path(command.argv[0]).name for command in runner.commands]


@pytest.mark.small
def test_each_program_of_a_shard_is_started_once():
    """Check that two shards cost one start, and a test that is no shard costs none."""
    assert _started(RecordingRunner(RecordingConsole())) == ["core.exe", "graph.exe"]


@pytest.mark.small
def test_a_program_runs_no_test_and_gets_the_environment_of_the_run():
    """Check that the start is the one CTest would make, without a case."""
    runner = RecordingRunner(RecordingConsole())
    _started(runner)
    assert runner.commands[0].argv[1:] == ("--gtest_list_tests", "--gtest_filter=-*")
    assert runner.commands[0].env == {"PATH": "p"}


@pytest.mark.small
def test_a_program_without_its_library_stops_the_check():
    """Check that the first program that cannot load ends it with its name."""
    runner = RecordingRunner(RecordingConsole()).script(exit_code=K_MISSING_LIBRARY)
    with pytest.raises(ProgramStartError, match="core.exe did not start"):
        _started(runner)
    assert len(runner.commands) == 1


@pytest.mark.small
def test_a_program_that_fails_after_its_start_is_left_to_the_run():
    """Check that an exit code the loader does not use is no fault of the start."""
    assert len(_started(RecordingRunner(RecordingConsole()).script(exit_code=1))) == 2


@pytest.mark.medium
def test_a_file_the_system_cannot_run_is_left_to_the_run(tmp_path):
    """Check that a cut-off link, which is no program, does not stop the run with a traceback."""
    program = tmp_path / "core.exe"
    program.write_bytes(b"no program")
    files = {tmp_path / "CTestTestfile.cmake":
             f'add_test([=[core.small_shard_0of1]=] "{program.as_posix()}")\n'}
    require_programs_start(tmp_path, None, platform="win32", files=MemoryFiles(files))


@pytest.mark.small
def test_another_system_is_not_asked():
    """Check that Linux, which shows no window, pays for no start."""
    assert _started(RecordingRunner(RecordingConsole()), "linux") == []
