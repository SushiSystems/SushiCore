# test_change_history.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests how the history printed by git is read."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.console_memory import RecordingConsole
from sushicore.map.change_history import GitChangeHistory
from sushicore.proc_memory import RecordingRunner


pytestmark = pytest.mark.small

#: What `git log --name-only --format=%x00` prints for two commits around an empty one.
K_PRINTED = "\0\n\nc.txt\n\0\n\0\n\na.txt\nb\u00fc.txt\n"


def _git(printed: str, exit_code: int = 0) -> RecordingRunner:
    """Returns a runner whose git prints *printed* and starts no process."""
    return RecordingRunner(RecordingConsole()).script(exit_code, tuple(printed.split("\n")))


def test_commits_lists_the_files_of_each_commit_newest_first():
    """Returns one set of paths per commit in git's order, and leaves out one without files."""
    assert GitChangeHistory(Path("r"), _git(K_PRINTED)).commits() == [
        frozenset({"c.txt"}), frozenset({"a.txt", "b\u00fc.txt"})
    ]


@pytest.mark.parametrize("runner", [
    _git("fatal: not a git repository", 128), _git(""),
    RecordingRunner(RecordingConsole()).script_missing(),
], ids=["no repository", "no commit", "no git"])
def test_commits_is_empty_where_git_has_no_history(runner):
    """Returns nothing when git fails, prints nothing or is not installed."""
    assert GitChangeHistory(Path("r"), runner).commits() == []


def test_commits_asks_git_once_in_the_repository():
    """Runs one `git log` in the folder it was made for, without merges."""
    runner = _git(K_PRINTED)
    GitChangeHistory(Path("r"), runner).commits()
    (command,) = runner.commands
    assert command.argv[:3] == ("git", "-C", "r") and {"log", "--no-merges"} <= set(command.argv)
