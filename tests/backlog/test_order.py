# test_order.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the age limits and the order `next` gives."""

from __future__ import annotations

import datetime

import pytest

from sushicore.backlog import Entry, decisions, is_late, next_work
from sushicore.backlog.store import IdMap

pytestmark = pytest.mark.small

K_TODAY = datetime.date(2026, 10, 28)


def _work(
    ident: str, priority: str = "P2", state: str = "open", days: int = 0, blocked_by: str = "",
) -> Entry:
    """Returns an entry opened some days before today."""
    opened = K_TODAY - datetime.timedelta(days=days)
    return Entry(ident, priority, state, "Do it", "it is done", blocked_by, "", "", opened)


@pytest.mark.parametrize(
    "priority, days, late",
    [("P0", 2, False), ("P0", 3, True), ("P1", 15, True), ("P2", 90, False), ("P3", 181, True)],
)
def test_an_entry_is_late_past_its_priority_limit(priority, days, late):
    """Each priority has its own age limit."""
    assert is_late(_work("B-1", priority, days=days), K_TODAY) is late


def test_next_orders_by_priority_then_age_then_id():
    """Higher priority first; inside a priority, the oldest first."""
    entries = [
        _work("B-1", "P2", days=50), _work("B-2", "P1", days=1),
        _work("B-3", "P2", days=80), _work("B-4", "P2", days=80),
    ]
    assert [e.ident for e in next_work(entries, (), K_TODAY)] == ["B-2", "B-3", "B-4", "B-1"]


def test_pins_come_first_in_their_order():
    """The owner's pins lead, in the order listed."""
    entries = [_work("B-1", "P0"), _work("B-2", "P3"), _work("B-3", "P3")]
    order = next_work(entries, ("B-3", "B-2"), K_TODAY)
    assert [e.ident for e in order] == ["B-3", "B-2", "B-1"]


def test_a_decision_is_never_returned_even_pinned():
    """A decision is the owner's."""
    entries = [_work("B-1", state="decision"), _work("B-2")]
    assert [e.ident for e in next_work(entries, ("B-1",), K_TODAY)] == ["B-2"]


def test_a_block_on_an_open_entry_holds_pinned_work_back():
    """A block on an open entry holds the work back, even pinned."""
    entries = [_work("B-2"), _work("B-3", state="blocked", blocked_by="B-2")]
    assert [e.ident for e in next_work(entries, ("B-3",), K_TODAY)] == ["B-2"]


def test_a_block_on_a_closed_entry_releases_the_work():
    """When every block is closed the blocked entry is ready."""
    entries = [_work("B-3", state="blocked", blocked_by="B-2")]
    assert [e.ident for e in next_work(entries, (), K_TODAY)] == ["B-3"]


@pytest.mark.parametrize(
    "blocked_by", ["external: vendor", "sushiweb B-1"], ids=["external", "sibling"],
)
def test_a_block_outside_the_repository_holds_the_work(blocked_by):
    """A block outside the repository is never known to be closed."""
    entries = [_work("B-3", state="blocked", blocked_by=blocked_by)]
    assert next_work(entries, (), K_TODAY) == []


def test_a_block_by_an_old_id_holds_the_work_while_its_entry_is_open():
    """A block written as KI-4 is read as the entry it became, which is open."""
    entries = [_work("B-2"), _work("B-3", state="blocked", blocked_by="KI-4")]
    resolve = IdMap({"KI-4": "B-2"}).resolved
    assert [e.ident for e in next_work(entries, (), K_TODAY, resolve=resolve)] == ["B-2"]


def test_count_cuts_the_list():
    """`count` keeps the first entries."""
    entries = [_work("B-1"), _work("B-2")]
    assert [e.ident for e in next_work(entries, (), K_TODAY, 1)] == ["B-1"]


def test_decisions_lists_the_owners_by_priority():
    """`decisions` lists only decisions, by priority."""
    entries = [_work("B-1"), _work("B-5", "P1", state="decision"), _work("B-6", "P0", state="decision")]
    assert [e.ident for e in decisions(entries)] == ["B-6", "B-5"]
