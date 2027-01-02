# ninja_dry_run.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Asks Ninja what a CMake build tree has left to build, without building it.

The reasoning is in the overview document in the version history, section `ninja_dry_run`.
"""

from __future__ import annotations

import re
from pathlib import Path

#: The build file of the dry run, one line that includes CMake's own.
K_DRY_RUN_FILE = "sushicore_dry_run.ninja"

#: What Ninja takes to list the steps of that file, with the reason of each, and to run none.
K_DRY_RUN_ARGUMENTS = ("-f", K_DRY_RUN_FILE, "-n", "-d", "explain")

_K_EXPLAINED = "ninja explain: "
#: A custom target without an output: CMake names a file nobody writes, so the step runs every time.
_K_RUNS_EVERY_TIME = re.compile(r"output (?:.*[/\\])?CMakeFiles[/\\][^/\\]+ doesn't exist")


def write_dry_run_file(build_dir: Path) -> None:
    """Writes the build file of the dry run into the Ninja tree at *build_dir*.

    Ninja leaves a dry run of `build.ninja` once it has listed the regeneration of that file, and a tree
    with CONFIGURE_DEPENDS globs always lists one. No step regenerates the file written here.
    """
    (build_dir / K_DRY_RUN_FILE).write_text("include build.ninja\n", encoding="utf-8")


def work_left(stdout: str, stderr: str) -> str | None:
    """Returns one line on the steps a dry run left, or None when a build would do nothing new.

    A custom target without an output, such as the copy of a DLL beside the programs, runs in every
    build and is not work left.
    """
    if "no work to do" in stdout:
        return None
    steps = [line for line in stdout.splitlines() if line.startswith("[")]
    reasons = [line.removeprefix(_K_EXPLAINED).strip()
               for line in stderr.splitlines() if line.startswith(_K_EXPLAINED)]
    changes = [reason for reason in reasons if _K_RUNS_EVERY_TIME.fullmatch(reason) is None]
    left = len(steps) - (len(reasons) - len(changes))
    if not steps:
        return "Ninja listed no step"
    if left <= 0 and not changes:
        return None
    return f"{max(left, 1)} step(s) left: {changes[0] if changes else steps[-1]}"
