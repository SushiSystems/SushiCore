# start_check.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds a test program that cannot load a library before CTest starts all of them.

See source/sushicore/testing/README.md.
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from pathlib import Path

from ..files import DiskFiles, Files
from ..loader_errors import require_started
from ..proc import CommandRunner
from .program_runner import run_with_timeout
from .shards import shard_executables

#: Makes a GoogleTest program start, list no test and end.
K_LIST_NOTHING = ("--gtest_list_tests", "--gtest_filter=-*")

#: The seconds after which a program is taken to have started.
K_START_SECONDS = 30.0


def require_programs_start(tree: Path, env: Mapping[str, str] | None, *, platform: str | None = None,
                           files: Files | None = None, runner: CommandRunner | None = None) -> None:
    """Start each program of the shards of *tree* once under *env*, on Windows alone.

    CTest makes Windows show a window for each start that fails, and it starts a program once a
    shard. Another system prints one line per test and needs no check. A file the system cannot
    run at all is left to CTest, which reports its tests as failed.

    Args:
        platform: The platform name to test against ``"win32"``; ``sys.platform`` when None.
        files: The disk when None.
        runner: Starts the programs; the quiet one when None.

    Raises:
        ProgramStartError: A program cannot load a library; none after it was started.
    """
    if (platform if platform is not None else sys.platform) != "win32":
        return
    environment = None if env is None else dict(env)
    for executable in shard_executables(tree, files if files is not None else DiskFiles()):
        command = [str(executable), *K_LIST_NOTHING]
        try:
            code = run_with_timeout(command, tree, environment, K_START_SECONDS, runner)
        except OSError:
            continue
        require_started(executable, code)
