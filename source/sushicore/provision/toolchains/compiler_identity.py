# compiler_identity.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads the version of a clang and the intel/llvm commit it was built from."""

from __future__ import annotations

import re
from pathlib import Path

from ...proc import CommandRunner, did_not_run
from ...quiet_runner import quiet_runner

#: Matches the clang version line that names the intel/llvm commit the compiler was built from.
_COMMIT_PATTERN = re.compile(
    r"clang version [^\s]+ \(https://github\.com/intel/llvm(?:\.git)? ([0-9a-f]{40})\)"
)


def read_clang_major(clang_path: Path, runner: CommandRunner | None = None) -> int | None:
    """Return the major version of the clang at *clang_path*, or None when it does not answer.

    Args:
        runner: Runs the compiler; the quiet runner when None.
    """
    code, out, _err = (runner or quiet_runner()).capture(
        [str(clang_path), "-dumpversion"], timeout=15)
    major = (out or "").strip().partition(".")[0]
    return int(major) if code == 0 and major.isdigit() else None


def read_intel_llvm_commit(clang_path: Path, runner: CommandRunner | None = None) -> str | None:
    """Return the intel/llvm commit *clang_path* was built from, or None.

    :param clang_path: Path to the compiler binary to query with ``--version``.
    :param runner: Runs the compiler; the quiet runner when ``None``.
    :return: The 40-character commit hash, or None on failure, timeout, or a
        version string that names no intel/llvm commit.
    """
    code, out, err = (runner or quiet_runner()).capture(
        [str(clang_path), "--version"], timeout=15)
    if did_not_run(str(clang_path), code, err):
        return None
    match = _COMMIT_PATTERN.search(out or "")
    return match.group(1) if match else None
