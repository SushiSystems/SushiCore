# test_store.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the store: area files, the counter, the ID map, the configuration and the index."""

from __future__ import annotations

import datetime
from pathlib import Path

import pytest

from sushicore.backlog import BacklogEditor, BacklogError, BacklogStore
from sushicore.backlog.errors import EntryNotFoundError
from sushicore.backlog.store import (
    AreaFile,
    IdLedger,
    IdMap,
    conflict_lines,
    format_ranges,
    parse_area,
    parse_id_map,
    parse_ranges,
    render_area,
)
from sushicore.files_memory import MemoryFiles

pytestmark = pytest.mark.small

K_AREA_PATH = Path("PHYSICS.md")


def _rows_out_of_shape() -> str:
    """Returns an area file with a row that has two cells."""
    return render_area(AreaFile("PHYSICS")) + "| B-9 | P1 |\n"


def test_an_area_file_round_trips_through_the_shape_the_tool_writes(memory_editor, memory_store):
    """What the tool writes it reads back unchanged, one table holding both."""
    memory_editor.add_work(area="PHYSICS", priority="P1", because="blocks-work", title="Fix the step", done_when="it passes")
    memory_editor.add_issue(
        area="PHYSICS", priority="P2", origin="toolchain", title="The link fails", done_when="the fix is taken",
        symptom="link.exe exits 1120", workaround="none")
    path = memory_store.area_path("PHYSICS")
    text = memory_store.files.read_text(path)
    parsed, faults = parse_area(path, text)
    assert faults == []
    assert render_area(parsed) == text
    assert [entry.ident for entry in parsed.entries()] == ["B-1", "B-2"]


def test_a_row_out_of_shape_is_a_fault():
    """A row of two cells is reported with its line."""
    _, faults = parse_area(K_AREA_PATH, _rows_out_of_shape())
    assert [fault.line for fault in faults] == [len(render_area(AreaFile("PHYSICS")).splitlines()) + 1]


def test_an_area_file_of_rw_and_ki_tables_asks_for_migrate():
    """A file written before B-<n> names the command that moves it."""
    text = "# Physics\n\n## Remaining work\n\n## Known issues\n"
    _, faults = parse_area(K_AREA_PATH, text)
    assert [fault.line for fault in faults] == [3, 5]
    assert "backlog migrate" in faults[0].message


def test_the_store_refuses_to_read_a_row_out_of_shape(memory_store):
    """A hand-edited row stops every command until it is put back."""
    memory_store.files.write_text(memory_store.area_path("PHYSICS"), _rows_out_of_shape())
    with pytest.raises(BacklogError):
        memory_store.read_area("PHYSICS")


def test_an_area_file_with_another_title_is_a_fault():
    """The first line is the title the tool writes."""
    text = render_area(AreaFile("PHYSICS")).replace("# Physics", "# Matter", 1)
    _, faults = parse_area(K_AREA_PATH, text)
    assert [fault.line for fault in faults] == [1]


def test_an_area_file_with_other_columns_is_a_fault():
    """The header of the table holds the columns of an entry."""
    text = render_area(AreaFile("PHYSICS")).replace(" Pri ", " Prio ", 1)
    _, faults = parse_area(K_AREA_PATH, text)
    assert [fault.line for fault in faults] == [3]


def test_merge_conflict_markers_are_dropped_when_tolerated(memory_editor, memory_store):
    """Renumber reads both sides of a conflict."""
    memory_editor.add_work(area="PHYSICS", priority="P1", because="blocks-work", title="Fix the step", done_when="it passes")
    path = memory_store.area_path("PHYSICS")
    lines = memory_store.files.read_text(path).splitlines()
    row = next(line for line in lines if line.startswith("| B-1 "))
    other = row.replace("Fix the step", "Fix the join")
    conflicted = "\n".join(
        [*lines[: lines.index(row)], "<<<<<<< HEAD", row, "=======", other, ">>>>>>> side",
         *lines[lines.index(row) + 1:]])
    parsed, faults = parse_area(path, conflicted, tolerate_conflicts=True)
    assert faults == []
    assert [entry.title for entry in parsed.rows] == ["Fix the step", "Fix the join"]


def test_conflict_lines_numbers_the_marker_lines_and_no_table_row():
    """The lines a merge leaves are found by number; a table row is never one."""
    text = "| B-1 | P1 |\n<<<<<<< HEAD\nours\n=======\ntheirs\n>>>>>>> side\n"
    assert conflict_lines(text) == [2, 4, 6]


def test_ledger_takes_numbers_in_order():
    """One counter gives every entry its number, from 1."""
    ledger = IdLedger()
    assert [ledger.take(), ledger.take(), ledger.take()] == ["B-1", "B-2", "B-3"]


def test_ledger_remembers_a_closed_number():
    """A closed number is reported closed and an open one is not."""
    ledger = IdLedger()
    ledger.close("B-1")
    assert (ledger.is_closed("B-1"), ledger.is_closed("B-2")) == (True, False)


def test_ledger_round_trips_through_ids_toml(memory_store):
    """IDs are never reused once closed, after the ledger is written and read back."""
    ledger = memory_store.ledger()
    ledger.take()
    ledger.close("B-1")
    memory_store.write_ledger(ledger)
    again = memory_store.ledger()
    assert (again.take(), again.is_closed("B-1")) == ("B-2", True)
    assert memory_store.files.read_text(memory_store.folder / "ids.toml") == 'next = 2\nclosed = "1"\n'


def test_ledger_of_rw_and_ki_counters_asks_for_migrate(memory_store):
    """The counters of before B-<n> name the command that moves them."""
    memory_store.files.write_text(
        memory_store.folder / "ids.toml", '[work]\nnext = 3\nclosed = ""\n\n[issue]\nnext = 2\nclosed = ""\n')
    with pytest.raises(BacklogError, match="backlog migrate"):
        memory_store.ledger()


@pytest.mark.parametrize(
    "ident, expected",
    [("B-7", "B-7"), ("RW-4", "B-4"), ("RW-9", "B-30"), ("KI-2", "B-31"), ("KI-5", None), ("X-1", None)],
)
def test_id_map_resolves_an_old_id_to_the_entry_it_became(ident, expected):
    """An RW keeps its number unless the map says otherwise; a KI is read only through the map."""
    id_map = IdMap({"RW-9": "B-30", "KI-2": "B-31"})
    assert id_map.resolve(ident) == expected


def test_id_map_round_trips_through_its_file(memory_store):
    """`ID_MAP.md` is a table of old and new IDs, read back as written."""
    memory_store.write_id_map(IdMap({"KI-2": "B-31", "RW-10": "B-10", "RW-9": "B-9"}))
    text = memory_store.files.read_text(memory_store.folder / "ID_MAP.md")
    assert text.splitlines()[-3:] == ["| KI-2 | B-31 |", "| RW-9 | B-9 |", "| RW-10 | B-10 |"]
    assert parse_id_map(text) == memory_store.id_map()
    assert memory_store.id_map().renames == {"KI-2": "B-31", "RW-9": "B-9", "RW-10": "B-10"}


def test_ranges_compress():
    """The closed IDs are written as ranges."""
    assert format_ranges({1, 2, 3, 7, 9, 10}) == "1-3,7,9-10"


def test_ranges_expand():
    """A list of ranges names every number in it."""
    assert parse_ranges("1-3,7,9-10") == {1, 2, 3, 7, 9, 10}


def test_config_without_areas_is_an_error():
    """A store names its areas."""
    path = Path("repo") / "docs" / "backlog" / "backlog.toml"
    store = BacklogStore(Path("repo"), files=MemoryFiles({path: "[backlog]\nareas = []\n"}))
    with pytest.raises(BacklogError):
        store.config()


def test_index_counts_each_area(memory_editor, memory_store):
    """The generated README counts entries by state and priority."""
    memory_editor.add_work(area="BUILD", priority="P0", because="blocks-work", title="Fix the gate", done_when="the gate passes")
    index = memory_store.files.read_text(memory_store.folder / "README.md")
    assert "| [Build](BUILD.md) | 1 | 0 | 1 | 0 | 0 | 1 | 0 | 0 | 0 |" in index


def test_index_links_the_id_map_when_the_store_has_one(memory_editor, memory_store):
    """An index of a migrated store links its ID map, so the map is reachable from the docs."""
    memory_store.files.write_text(memory_store.folder / "ID_MAP.md", "# ID map\n")
    memory_editor.add_work(area="BUILD", priority="P2", title="Fix the gate", done_when="the gate passes")
    index = memory_store.files.read_text(memory_store.folder / "README.md")
    assert "[ID map](ID_MAP.md)" in index


def test_find_names_the_area(memory_editor, memory_store):
    """`find` locates an entry."""
    memory_editor.add_work(area="BUILD", priority="P2", title="Fix the gate", done_when="the gate passes")
    assert memory_store.find("B-1").area == "BUILD"


def test_find_reads_an_old_id_through_the_map(memory_editor, memory_store):
    """An ID from before B-<n> finds the entry it became."""
    memory_editor.add_work(area="BUILD", priority="P2", title="Fix the gate", done_when="the gate passes")
    memory_store.write_id_map(IdMap({"KI-3": "B-1"}))
    assert memory_store.find("KI-3").entry.ident == "B-1"


def test_find_raises_for_an_unknown_id(memory_store):
    """`find` says an ID is not open."""
    with pytest.raises(EntryNotFoundError):
        memory_store.find("B-2")


def test_an_entry_is_added_and_found_with_no_disk():
    """The store keeps its promise on the in-memory files: config, ledger, area and index."""
    files = MemoryFiles()
    store = BacklogStore(Path("repo"), lambda: datetime.date(2026, 10, 28), files)
    editor = BacklogEditor(store, owner_allows=lambda _entry: True)
    editor.add_area("PHYSICS")
    editor.add_work(area="PHYSICS", priority="P1", because="blocks-work", title="Fix the step", done_when="it passes")
    [entry] = store.entries()
    assert store.find(entry.ident).area == "PHYSICS"
    assert files.is_file(store.area_path("PHYSICS"))
    assert "PHYSICS" in store.render_index()
