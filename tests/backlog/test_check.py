# test_check.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the rules `backlog check` enforces."""

from __future__ import annotations

import dataclasses
import datetime
from pathlib import Path

import pytest

from sushicore.backlog import BacklogStore, Entry, check_backlog, late_entries
from sushicore.backlog.check import (
    BacklogCheck,
    rule_blocked_ready,
    rule_ids,
    rule_pins,
    rule_references,
    rule_sorted,
)
from sushicore.backlog.store import AreaFile, BacklogConfig, IdLedger, IdMap, Located

K_DAY = datetime.date(2026, 10, 28)
K_ROOT = Path("repo")
K_AREA_FILE = K_ROOT / "docs" / "backlog" / "PHYSICS.md"
K_TOPIC = K_ROOT / "docs" / "design" / "PHYSICS" / "README.md"


def _messages(store: BacklogStore) -> list[str]:
    """Returns the message of every fault."""
    return [fault.message for fault in check_backlog(store)]


def _work(editor, **changes):
    """Adds a work entry with default values."""
    values = dict(area="PHYSICS", priority="P2", title="Fix the step", done_when="it passes")
    values.update(changes)
    return editor.add_work(**values)


def _entry(
    ident: str = "B-1", state: str = "open", blocked_by: str = "", source: str = "",
) -> Entry:
    """Returns an entry with default values."""
    return Entry(ident, "P2", state, "Fix the step", "it passes", blocked_by, source, "", K_DAY)


def _located(*entries: Entry) -> list[Located]:
    """Returns each entry as read from the PHYSICS file."""
    return [Located(entry, K_AREA_FILE, 1, "PHYSICS") for entry in entries]


def _faults(rule, store: BacklogStore, **values) -> list[str]:
    """Returns the messages a rule yields on a check built from values, with no file read."""
    return [fault.message for fault in rule(BacklogCheck(store, **values))]


def _pins(count: int) -> tuple[str, ...]:
    """Returns `count` pins, B-1 onward."""
    return tuple(f"B-{number}" for number in range(1, count + 1))


@pytest.mark.small
def test_a_store_after_add_work_and_add_issue_is_clean(memory_editor, memory_store):
    """A store built by `add work` and `add issue` checks clean, every file read through the port."""
    _work(memory_editor)
    memory_editor.add_issue(
        area="BUILD", priority="P2", origin="toolchain", title="The link fails", done_when="the fix is taken",
        symptom="link.exe exits 1120", workaround="none")
    assert _messages(memory_store) == []


@pytest.mark.medium
def test_a_repository_without_a_store_is_clean(tmp_path: Path):
    """A repository with no docs/backlog/ has nothing to check."""
    assert check_backlog(BacklogStore(tmp_path)) == []


@pytest.mark.medium
def test_a_hand_edit_that_changes_the_shape_is_a_fault(editor, store):
    """A file the tool would not write fails."""
    _work(editor)
    path = store.area_path("PHYSICS")
    path.write_text(path.read_text(encoding="utf-8").replace("| B-1 |", "|B-1|"), encoding="utf-8")
    assert any("shape the tool writes" in message for message in _messages(store))


@pytest.mark.small
def test_a_file_with_conflict_markers_is_the_only_fault(memory_editor, memory_store):
    """A conflicted `ids.toml` is one fault with its remedy; no rule reports what the unread files hide."""
    _work(memory_editor)
    memory_store.write_detail("B-1", "# B-1\n")
    path = memory_store.folder / "ids.toml"
    text = memory_store.files.read_text(path)
    memory_store.files.write_text(path, f"<<<<<<< HEAD\n{text}=======\n{text}>>>>>>> side\n")
    faults = check_backlog(memory_store)
    assert [(fault.path.name, fault.line, fault.message) for fault in faults] == [
        ("ids.toml", 1, "an unresolved merge conflict; run `backlog renumber`, which merges both sides"),
    ]


@pytest.mark.small
def test_conflict_markers_in_the_configuration_ask_for_a_hand_merge(memory_editor, memory_store):
    """`renumber` reads the configuration, so a conflict in it cannot be merged by that command."""
    _work(memory_editor)
    path = memory_store.folder / "backlog.toml"
    memory_store.files.write_text(path, "<<<<<<< HEAD\n[backlog]\n=======\n[backlog]\n>>>>>>> side\n")
    assert _messages(memory_store) == ["an unresolved merge conflict; resolve the areas and the pins by hand"]


@pytest.mark.small
def test_an_unreadable_configuration_is_the_only_fault(memory_editor, memory_store):
    """A configuration that is not TOML is reported alone, not with a fault for every detail file."""
    _work(memory_editor)
    memory_store.write_detail("B-1", "# B-1\n")
    memory_store.files.write_text(memory_store.folder / "backlog.toml", "not toml at all")
    faults = check_backlog(memory_store)
    assert [fault.path.name for fault in faults] == ["backlog.toml"]


@pytest.mark.small
def test_a_duplicate_id_is_a_fault(memory_store):
    """Two branches that took one number are sent to `renumber`."""
    found = _faults(
        rule_ids, memory_store, ledger=IdLedger(3),
        located=_located(_entry("B-1"), _entry("B-1")),
    )
    assert found == ["B-1: the ID is used twice; run `backlog renumber`"]


@pytest.mark.small
def test_an_id_at_or_past_the_counter_is_a_fault(memory_store):
    """An entry numbered past `ids.toml` was written by a branch that never took the number."""
    found = _faults(
        rule_ids, memory_store, ledger=IdLedger(2),
        located=_located(_entry("B-7")),
    )
    assert found == ["B-7: at or past the counter in ids.toml; run `backlog renumber`"]


@pytest.mark.small
def test_an_id_that_was_closed_is_a_fault(memory_store):
    """A closed number is never reused."""
    found = _faults(
        rule_ids, memory_store,
        ledger=IdLedger(5, {2}),
        located=_located(_entry("B-2")),
    )
    assert found == ["B-2: the ID was closed and is never reused"]


@pytest.mark.medium
def test_a_source_path_that_does_not_exist_is_a_fault(editor, store):
    """A Source names a path that exists from the repository root."""
    _work(editor, source="docs/design/README.md")
    assert any("does not exist" in message for message in _messages(store))


@pytest.mark.medium
def test_a_source_path_that_exists_is_clean(editor, store):
    """A Source naming a file of the repository raises no fault."""
    _work(editor, source="docs/design/README.md")
    (store.root / "docs" / "design" / "README.md").write_text("# Design\n", encoding="utf-8")
    assert _messages(store) == []


@pytest.mark.small
def test_a_reference_to_no_open_entry_is_a_fault(memory_store):
    """A cited ID names an entry that is still open."""
    found = _faults(
        rule_references, memory_store,
        located=_located(_entry("B-2", state="blocked", blocked_by="B-9")),
    )
    assert found == ["B-2: 'B-9' names no open entry"]


@pytest.mark.small
def test_a_reference_by_an_old_id_is_read_through_the_map(memory_store):
    """A block written with an ID from before B-<n> names the entry it became, so it is no fault."""
    found = _faults(
        rule_references, memory_store, id_map=IdMap({"KI-4": "B-7"}),
        located=_located(_entry("B-2", state="blocked", blocked_by="KI-4, RW-1"), _entry("B-7"), _entry("B-1")),
    )
    assert found == []


@pytest.mark.small
def test_a_blocked_entry_whose_blocks_closed_must_be_opened(memory_store):
    """A block on a closed entry is stale."""
    found = _faults(
        rule_blocked_ready, memory_store,
        located=_located(_entry("B-2", state="blocked", blocked_by="B-1")),
    )
    assert found == ["B-2: every block is closed; set State to open"]


@pytest.mark.small
def test_an_entry_past_the_age_limit_of_its_priority_is_listed_and_not_a_fault(
    memory_editor, memory_store,
):
    """A P0 entry past its 2-day limit is reported as late; the date never fails the check."""
    _work(memory_editor, priority="P0", because="broken-gate")
    later = BacklogStore(memory_store.root, lambda: memory_store.today() + datetime.timedelta(days=3),
                         memory_store.files)
    late = [entry.ident for entry in late_entries(later, later.today())]
    assert (late, _messages(later)) == (["B-1"], [])


@pytest.mark.small
def test_an_entry_at_the_age_limit_of_its_priority_is_not_late(memory_editor, memory_store):
    """A P0 entry 2 days old is at its limit, not past it."""
    _work(memory_editor, priority="P0", because="broken-gate")
    today = memory_store.today() + datetime.timedelta(days=2)
    assert late_entries(memory_store, today) == []


@pytest.mark.small
def test_a_pin_on_a_closed_entry_is_a_fault(memory_store):
    """Pins name open work."""
    found = _faults(rule_pins, memory_store, config=BacklogConfig(("PHYSICS",), ("B-9",)))
    assert found == ["the pin B-9 names no open entry"]


@pytest.mark.small
def test_a_pin_on_a_decision_is_a_fault(memory_store):
    """The owner takes a decision, so it is never pinned."""
    found = _faults(
        rule_pins, memory_store, config=BacklogConfig(("PHYSICS",), ("B-1",)),
        located=_located(_entry("B-1", state="decision")),
    )
    assert found == ["the pin B-1 is a decision; the owner takes it, not an agent"]


@pytest.mark.small
def test_more_pins_than_the_ceiling_is_a_fault(memory_store):
    """Ten pins are the most the owner keeps."""
    found = _faults(
        rule_pins, memory_store, config=BacklogConfig(("PHYSICS",), _pins(11)),
        located=_located(*(_entry(pin) for pin in _pins(11))),
    )
    assert found == ["11 pins; the ceiling is 10"]


@pytest.mark.small
def test_the_rows_of_a_table_out_of_id_order_are_a_fault(memory_store):
    """Rows are sorted by ID."""
    area = AreaFile("PHYSICS", rows=[_entry("B-2"), _entry("B-1")])
    assert _faults(rule_sorted, memory_store, areas=[area]) == ["the rows of a table are sorted by ID"]


@pytest.mark.medium
def test_a_stale_index_is_a_fault(editor, store):
    """The index is regenerated by every command."""
    _work(editor)
    (store.folder / "README.md").write_text("# Backlog\n", encoding="utf-8")
    assert any("stale" in message for message in _messages(store))


@pytest.mark.medium
def test_a_detail_whose_entry_is_closed_is_a_fault(editor, store):
    """A detail belongs to an open entry."""
    store.write_detail("B-5", "# B-5\n")
    assert any("B-5 is closed" in message for message in _messages(store))


@pytest.mark.small
def test_check_backlog_warns_when_given_open_designs(memory_store):
    """The open_designs argument is deprecated, since no rule reads it."""
    with pytest.warns(DeprecationWarning, match="read by no rule"):
        check_backlog(memory_store, lambda: [K_TOPIC])


@pytest.mark.medium
def test_the_id_map_is_a_file_of_the_store(editor, store):
    """`ID_MAP.md` is written by `backlog migrate` and known to the check."""
    store.write_id_map(IdMap({"KI-1": "B-1"}))
    assert _messages(store) == []


@pytest.mark.medium
def test_a_file_the_store_does_not_know_is_a_fault(editor, store):
    """Only the configured areas live in docs/backlog."""
    (store.folder / "NOTES.md").write_text("# Notes\n", encoding="utf-8")
    assert any("not a file of the store" in message for message in _messages(store))
