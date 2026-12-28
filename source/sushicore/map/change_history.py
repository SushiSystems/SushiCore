# change_history.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads which files the recent commits of a repository changed together."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, final

from ..proc import CommandRunner
from ..quiet_runner import quiet_runner


K_COMMITS = 2000


class ChangeHistory(Protocol):
    """Gives the files each commit of a repository changed."""

    def commits(self) -> list[frozenset[str]]:
        """Returns the paths each commit changed, the newest commit first."""
        ...


@final
class GitChangeHistory:
    """Reads the last commits of a git working tree, merges left out."""

    def __init__(self, root: Path, runner: CommandRunner | None = None) -> None:
        """Keeps *root*, the top folder, and *runner*, which starts git; the real one when None."""
        self._root = root
        self._runner = runner

    def commits(self) -> list[frozenset[str]]:
        """Returns the paths each commit changed, or an empty list where git has no history."""
        command = [
            "git", "-C", str(self._root), "-c", "core.quotepath=off", "log", "--no-merges",
            "--no-renames", "--relative", "-n", str(K_COMMITS), "--name-only", "--format=%x00",
        ]
        try:
            code, printed, _ = (self._runner or quiet_runner()).capture(command, encoding="utf-8")
        except OSError:
            return []
        entries = printed.split("\0") if code == 0 else []
        changed = (frozenset(line for line in entry.splitlines() if line) for entry in entries)
        return [paths for paths in changed if paths]
