# test_owner_dialog.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what the request for the owner's permission shows and how it answers with no screen."""

from __future__ import annotations

import datetime
from pathlib import Path

import pytest

from sushicore.backlog import Entry
from sushicore.backlog.owner_dialog import ask_owner, question_for

K_ENTRY = Entry("B-3", "P3", "open", "Tidy the reader", "the reader is tidy", "", "", "",
                datetime.date(2026, 1, 1))


def _no_screen():
    """Stands for a machine where no window can open."""
    raise RuntimeError("no display")


@pytest.mark.small
def test_ask_owner_answers_no_when_no_window_can_open():
    """A machine with no screen never gives a permission."""
    assert ask_owner(K_ENTRY, Path("repo"), open_window=_no_screen) is False


@pytest.mark.small
def test_question_for_names_the_priority_title_criterion_and_repository():
    """The owner decides from the window alone."""
    text = question_for(K_ENTRY, Path("repo"))
    assert all(part in text for part in ("P3", "Tidy the reader", "the reader is tidy", "repo"))
