# start_check.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds a test program that cannot start before CTest starts all of them.

See source/sushicore/testing/README.md.
"""

from __future__ import annotations

import sys
from pathlib import Path

from ..files import Files
from ..loader_errors import loader_failure
from .module_tests import ModuleTests
from .shard_registrations import shard_registrations
from .shards import program_executable

#: Makes a GoogleTest program start, list no test and end.
K_LIST_NOTHING = ("--gtest_list_tests", "--gtest_filter=-*")

#: The seconds after which a program is taken to have started.
K_START_SECONDS = 30.0


def start_fault(module: ModuleTests, tree: Path, files: Files, platform: str | None = None) -> str:
    """Return why a test program of *tree* cannot start, or '' when each does.

    Only Windows is asked: CTest makes it show a window for each start that fails, and a run starts
    every shard. Another system prints one line per test.

    Args:
        platform: The platform name to test against ``"win32"``; ``sys.platform`` when None.
    """
    if (platform if platform is not None else sys.platform) != "win32" or module.run_program is None:
        return ""
    programs = {program_executable(tree, shard.program, files): shard.program
                for shard in shard_registrations(tree, files)}
    for executable, program in programs.items():
        if executable is None:
            continue
        reason = loader_failure(module.run_program(program, K_LIST_NOTHING, timeout=K_START_SECONDS))
        if reason:
            return f"{executable.name} does not start: {reason}."
    return ""
