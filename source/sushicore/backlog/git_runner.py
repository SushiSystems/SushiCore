# git_runner.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Runs git in a checkout and returns its output, or None when git cannot answer."""

from __future__ import annotations

from pathlib import Path

from ..proc import CommandRunner
from ..quiet_runner import quiet_runner


def run_git(root: Path, *arguments: str, runner: CommandRunner | None = None) -> str | None:
    """Runs git in *root* and returns its output, or None when it fails or is not installed.

    *runner* spawns git; the real one when None.
    """
    try:
        code, stdout, _ = (runner if runner is not None else quiet_runner()).capture(
            ["git", "-C", str(root), *arguments], encoding="utf-8")
    except OSError:
        return None
    return stdout if code == 0 else None
