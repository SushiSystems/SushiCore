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
from sushicore.profile import ModuleProfile
from sushicore.testing.module_tests import ModuleTests
from sushicore.testing.start_check import start_fault

pytestmark = pytest.mark.small

K_TREE = Path("/repo/build")
K_MISSING_LIBRARY = 0xC0000135


def _shard(name: str, program: str) -> str:
    """Return the CTest lines that register one shard of *program*."""
    return (f'add_test([=[{name}_shard_0of1]=] "/repo/build/{program}.exe" "--gtest_filter=Small_*")\n'
            f'set_tests_properties([=[{name}_shard_0of1]=] PROPERTIES ENVIRONMENT "GTEST_TOTAL_SHARDS=1")\n')


def _fault(codes: dict[str, int], platform: str = "win32") -> tuple[str, list[str]]:
    """Return the fault of a tree with two programs and three shards, and the shards started."""
    started = []

    def run(program, arguments, *, timeout):
        """Record the start and end with the program's code."""
        started.append(program)
        return codes.get(program, 0)

    module = ModuleTests(profile=ModuleProfile(name="sushitrack", program="st", env_prefix="ST"),
                         project_root=lambda: K_TREE, console=RecordingConsole,
                         build_tree=lambda: K_TREE, run_ctest=run, run=run, run_program=run)
    files = MemoryFiles({K_TREE / "CTestTestfile.cmake": _shard("core.small", "core")
                         + _shard("graph.small", "graph") + _shard("graph.medium", "graph")})
    return start_fault(module, K_TREE, files, platform), started


def test_each_program_is_started_once_and_a_sound_tree_has_no_fault():
    """Check that two shards of one program cost one start."""
    fault, started = _fault({})
    assert (fault, len(started)) == ("", 2)


def test_a_program_without_its_library_is_named_with_the_reason():
    """Check that the fault carries the program's file and what the exit code means."""
    fault, _ = _fault({"core": K_MISSING_LIBRARY})
    assert fault.startswith("core.exe does not start: a library it needs")


def test_a_program_that_fails_after_its_start_is_no_fault():
    """Check that an exit code the loader does not use is left to the run."""
    assert _fault({"core": 1})[0] == ""


def test_another_system_is_not_asked():
    """Check that Linux, which shows no window, pays for no start."""
    assert _fault({"core": K_MISSING_LIBRARY}, "linux") == ("", [])
