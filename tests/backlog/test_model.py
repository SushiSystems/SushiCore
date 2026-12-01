# test_model.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the backlog entry: its row, its values and its ceilings."""

from __future__ import annotations

import datetime

import pytest

from sushicore.backlog import Entry, RowError
from sushicore.backlog.model import join_row, normal_origin, split_row

pytestmark = pytest.mark.small

K_DAY = datetime.date(2026, 10, 1)


def _entry(**changes) -> Entry:
    """Returns a valid entry with some values changed."""
    values = dict(
        ident="B-4", priority="P1", state="open", title="Fix the step",
        done_when="the step test passes", blocked_by="", source="", origin="", opened=K_DAY,
    )
    values.update(changes)
    return Entry(**values)


def test_row_round_trip_keeps_a_pipe_inside_a_cell():
    """A cell holding a pipe is escaped on write and read back whole."""
    entry = _entry(title="Read a | b")
    line = join_row(entry.cells())
    assert "\\|" in line
    assert Entry.from_cells(split_row(line)) == entry


def test_from_cells_rejects_a_row_with_a_cell_missing():
    """A row of eight cells is not an entry."""
    with pytest.raises(RowError):
        Entry.from_cells(_entry().cells()[:-1])


def test_from_cells_rejects_a_date_that_is_not_iso():
    """Opened holds an ISO date."""
    cells = _entry().cells()
    cells[-1] = "28/10/2026"
    with pytest.raises(RowError):
        Entry.from_cells(cells)


def test_a_valid_entry_has_no_problem():
    """A filled entry within its ceilings passes."""
    assert _entry().problems() == []


@pytest.mark.parametrize(
    "changes, fragment",
    [
        ({"priority": "P5"}, "Pri"),
        ({"state": "done"}, "State"),
        ({"title": "x" * 91}, "Title is 91"),
        ({"done_when": "x" * 161}, "Done when is 161"),
        ({"state": "blocked"}, "Blocked by"),
        ({"blocked_by": "B-2"}, "Blocked by"),
        ({"state": "blocked", "blocked_by": "soon"}, "'soon'"),
        ({"source": "docs/a.md"}, "Source"),
        ({"ident": "RW-4"}, "ID is B-<n>"),
        ({"origin": "own"}, "Origin"),
        ({"origin": "sushiruntime"}, "Origin"),
    ],
)
def test_problems_name_the_broken_value(changes, fragment):
    """Each broken value is reported by its column."""
    assert any(fragment in problem for problem in _entry(**changes).problems())


def test_blocked_by_a_sibling_names_the_blocks():
    """A sibling's ID and a local ID are both blocks."""
    entry = _entry(state="blocked", blocked_by="sushiruntime B-22, B-3")
    assert entry.problems() == []
    assert entry.blocks() == ["sushiruntime B-22", "B-3"]


def test_blocked_by_an_id_from_before_b_still_parses():
    """A block written with an old RW or KI ID is a block, read later through the ID map."""
    entry = _entry(state="blocked", blocked_by="RW-3, KI-2")
    assert entry.problems() == []
    assert entry.blocks() == ["RW-3", "KI-2"]


def test_blocked_by_an_external_reason_is_valid():
    """An external reason is a block with no ID."""
    assert _entry(state="blocked", blocked_by="external: the vendor's fix").problems() == []


def test_with_value_refuses_the_id():
    """The ID cannot be set."""
    with pytest.raises(RowError):
        _entry().with_value("ID", "B-9")


@pytest.mark.parametrize("origin", ["", "toolchain", "dependency", "sushiruntime B-4", "sushiruntime KI-4"])
def test_each_origin_of_the_standard_is_valid(origin):
    """Origin is empty for own, the toolchain, a dependency, or a sibling's entry."""
    assert _entry(origin=origin).problems() == []


def test_a_sibling_origin_is_cited_after_the_blocks():
    """A sibling's entry the entry comes from counts as a citation."""
    entry = _entry(state="blocked", blocked_by="B-2", origin="sushiruntime B-4")
    assert entry.cited() == ["B-2", "sushiruntime B-4"]


def test_own_is_written_as_the_empty_origin():
    """`own` given on the command line is the empty cell."""
    assert (normal_origin("own"), normal_origin(" toolchain ")) == ("", "toolchain")
