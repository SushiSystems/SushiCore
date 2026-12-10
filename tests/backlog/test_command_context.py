# test_command_context.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what every command shares: how an entry prints and how a path is shown."""

from __future__ import annotations

import datetime
from pathlib import Path

import pytest

from sushicore.backlog import Entry
from sushicore.backlog.command_context import entry_line, shown_path

K_DAY = datetime.date(2026, 10, 28)


def _work(state: str = "open") -> Entry:
    """Returns an entry opened on the day itself."""
    return Entry("B-1", "P2", state, "Fix the step", "it passes", "", "", "", K_DAY)


@pytest.mark.small
def test_a_work_entry_prints_its_priority_state_age_and_title():
    """The line of an entry is what `list` and `next` show."""
    assert entry_line(_work(), K_DAY) == "B-1 P2 open 0d: Fix the step"


@pytest.mark.small
def test_a_path_under_the_root_is_shown_from_it_and_one_outside_is_shown_whole():
    """A fault names a file from the repository root when it can."""
    root = Path("repo")
    assert (shown_path(root / "docs" / "a.md", root), shown_path(Path("other") / "b.md", root)) == (
        "docs/a.md", str(Path("other") / "b.md"))
