# test_owner_dialog.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what the request for the owner's permission shows and how it answers without a terminal."""

from __future__ import annotations

import datetime
from pathlib import Path

import pytest

from sushicore.backlog import Entry
from sushicore.backlog.owner_dialog import ask_owner, question_for

pytestmark = pytest.mark.small

K_ENTRY = Entry("B-3", "P3", "open", "Tidy the reader", "the reader is tidy", "", "", "",
                datetime.date(2026, 1, 1))


def _answer(text):
    """Returns the owner's answer when the terminal gives back *text*."""
    return ask_owner(K_ENTRY, Path("repo"), at_terminal=lambda: True, read=lambda _prompt: text)


def test_ask_owner_answers_no_without_a_terminal_and_reads_nothing():
    """A harness with no terminal never gives a permission."""
    asked = []
    assert ask_owner(K_ENTRY, Path("repo"), at_terminal=lambda: False, read=asked.append) is False
    assert asked == []


@pytest.mark.parametrize("text, allowed", [("y", True), (" YES ", True), ("", False), ("n", False), ("maybe", False)])
def test_ask_owner_allows_only_a_yes(text, allowed):
    """An empty line is a no."""
    assert _answer(text) is allowed


@pytest.mark.parametrize("stop", [EOFError, KeyboardInterrupt])
def test_ask_owner_takes_a_closed_or_interrupted_terminal_as_no(stop):
    """The question ends without a permission when nobody answers it."""

    def read(_prompt):
        """Stands for a terminal that closes under the question."""
        raise stop

    assert ask_owner(K_ENTRY, Path("repo"), at_terminal=lambda: True, read=read) is False


def test_question_for_names_the_priority_title_criterion_and_repository():
    """The owner decides from the question alone."""
    text = question_for(K_ENTRY, Path("repo"))
    assert all(part in text for part in ("P3", "Tidy the reader", "the reader is tidy", "repo"))
