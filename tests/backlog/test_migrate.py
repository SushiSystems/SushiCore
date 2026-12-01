# test_migrate.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests `migrate`: a store of RW and KI tables moved to one table of B-<n>, with its ID map."""

from __future__ import annotations

import pytest

from sushicore.backlog import BacklogMigrator, BacklogStore, RefusedChangeError, check_backlog

pytestmark = pytest.mark.medium

K_WORK_HEAD = (
    "| ID | Pri | State | Title | Done when | Blocked by | Source | Opened |\n"
    "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
)
K_ISSUE_HEAD = (
    "| ID | Origin | Symptom | Workaround | Fix | Source | Opened |\n"
    "| --- | --- | --- | --- | --- | --- | --- |\n"
)
K_PHYSICS = (
    "# Physics\n\n## Remaining work\n\n" + K_WORK_HEAD
    + "| RW-3 | P1 | open | Fix the step | it passes |  | `modules/physics` | 2026-10-20 |\n"
    + "| RW-4 | P2 | blocked | Fix the join | it passes | KI-3 |  | 2026-10-21 |\n"
    + "\n## Known issues\n\n" + K_ISSUE_HEAD
    + "| KI-2 | own | The step drifts | restart | RW-3 |  | 2026-10-22 |\n"
    + "| KI-3 | toolchain | The link fails | none |  |  | 2026-10-23 |\n"
)
K_BUILD = "# Build\n\n## Remaining work\n\n" + K_WORK_HEAD + "\n## Known issues\n\n" + K_ISSUE_HEAD
K_IDS = '[work]\nnext = 5\nclosed = "1-2"\n\n[issue]\nnext = 4\nclosed = "1"\n'


def _write_rw_and_ki_store(store: BacklogStore) -> None:
    """Writes a store as the tool wrote it before B-<n>: two tables per area, two counters, a pin and two details."""
    folder = store.folder
    (folder / "backlog.toml").write_text(
        '[backlog]\nareas = ["BUILD", "PHYSICS"]\npins = ["RW-3"]\n', encoding="utf-8")
    (folder / "ids.toml").write_text(K_IDS, encoding="utf-8")
    (folder / "PHYSICS.md").write_text(K_PHYSICS, encoding="utf-8")
    (folder / "BUILD.md").write_text(K_BUILD, encoding="utf-8")
    (folder / "detail").mkdir()
    (folder / "detail" / "KI-2.md").write_text("# KI-2 The step drifts\n\nIt drifts after an hour.\n", encoding="utf-8")
    (folder / "detail" / "RW-4.md").write_text("# RW-4 Fix the join\n\nThe join is loose.\n", encoding="utf-8")


def test_migrate_moves_rw_and_ki_rows_to_b_rows_and_writes_the_id_map(store):
    """RW keeps its number, KI takes the next free one in number order, and ID_MAP.md names each."""
    _write_rw_and_ki_store(store)
    result = BacklogMigrator(store).run()
    assert result.renames == (("RW-3", "B-3"), ("RW-4", "B-4"), ("KI-2", "B-5"), ("KI-3", "B-6"))
    rows = [entry.cells() for entry in store.entries()]
    assert rows == [
        ["B-3", "P1", "open", "Fix the step", "it passes", "", "`modules/physics`", "", "2026-10-20"],
        ["B-4", "P2", "blocked", "Fix the join", "it passes", "B-6", "", "", "2026-10-21"],
        ["B-5", "P2", "blocked", "The step drifts", "B-3 is closed and the symptom is gone", "B-3", "", "",
         "2026-10-22"],
        ["B-6", "P1", "blocked", "The link fails", "the fix from the toolchain is taken",
         "external: the fix from the toolchain", "", "toolchain", "2026-10-23"],
    ]
    id_map = (store.folder / "ID_MAP.md").read_text(encoding="utf-8")
    assert id_map.splitlines()[-4:] == [
        "| KI-2 | B-5 |", "| KI-3 | B-6 |", "| RW-3 | B-3 |", "| RW-4 | B-4 |"]


def test_migrate_keeps_the_closed_numbers_and_moves_the_counter_past_every_id(store):
    """The one counter starts after the last KI took its number; closed RW numbers stay closed."""
    _write_rw_and_ki_store(store)
    BacklogMigrator(store).run()
    ledger = store.ledger()
    assert (ledger.next, ledger.closed) == (7, {1, 2})


def test_migrate_moves_the_pins_and_the_details_to_the_new_ids(store):
    """A pin names the new ID; a KI's symptom, workaround and fix join its detail file under the new name."""
    _write_rw_and_ki_store(store)
    BacklogMigrator(store).run()
    detail = store.folder / "detail"
    assert store.config().pins == ("B-3",)
    assert sorted(path.name for path in detail.iterdir()) == ["B-4.md", "B-5.md", "B-6.md"]
    assert (detail / "B-5.md").read_text(encoding="utf-8") == (
        "# B-5 The step drifts\n\nIt drifts after an hour.\n\n"
        "- Symptom: The step drifts\n- Workaround: restart\n- Fix: RW-3\n")
    assert (detail / "B-4.md").read_text(encoding="utf-8").startswith("# B-4 Fix the join\n")


def test_migrate_leaves_a_store_the_check_passes_and_old_ids_still_find_their_entries(store):
    """The migrated store checks clean, and RW-4 and KI-3 still name the entries they became."""
    _write_rw_and_ki_store(store)
    BacklogMigrator(store).run()
    assert check_backlog(store) == []
    assert (store.find("RW-4").entry.ident, store.find("KI-3").entry.ident) == ("B-4", "B-6")


def test_migrate_refuses_a_store_that_holds_b_already(store):
    """A second run has nothing to move and changes nothing."""
    _write_rw_and_ki_store(store)
    BacklogMigrator(store).run()
    with pytest.raises(RefusedChangeError):
        BacklogMigrator(store).run()
