# test_editor.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the changes the backlog commands make: add, set, move, close, pins and areas."""

from __future__ import annotations

import pytest

from sushicore.backlog import BacklogEditor, RefusedChangeError
from sushicore.backlog.errors import EntryNotFoundError
from sushicore.backlog.store import K_PIN_CEILING, IdMap


def _work(editor, area: str = "PHYSICS", **changes):
    """Adds a work entry with default values."""
    values = dict(area=area, priority="P2", title="Fix the step", done_when="it passes")
    values.update(changes)
    return editor.add_work(**values)


def _issue(editor, **changes):
    """Adds an entry for a condition a reader meets, with default values."""
    values = dict(
        area="BUILD", priority="P2", origin="toolchain", title="The link fails", done_when="the fix is taken",
        symptom="link.exe exits 1120", workaround="none")
    values.update(changes)
    return editor.add_issue(**values)


def _pinned(editor, count: int) -> None:
    """Adds `count` work entries and pins each, in order."""
    for _ in range(count):
        editor.pin(_work(editor).ident)


@pytest.mark.small
def test_add_takes_the_next_id_of_the_one_counter(memory_editor):
    """Work and issues share one counter of B-<n>."""
    first = _work(memory_editor)
    issue = _issue(memory_editor)
    second = _work(memory_editor)
    assert (first.ident, issue.ident, second.ident) == ("B-1", "B-2", "B-3")


@pytest.mark.small
def test_add_issue_writes_the_symptom_and_workaround_to_the_detail_file(memory_editor, memory_store):
    """The row holds the entry; the detail file holds what a reader sees and does."""
    entry = _issue(memory_editor, origin="own", workaround="link twice")
    detail = memory_store.files.read_text(memory_store.detail_path(entry.ident))
    assert detail == "# B-1 The link fails\n\n- Symptom: link.exe exits 1120\n- Workaround: link twice\n"
    assert (entry.origin, entry.state) == ("", "open")


@pytest.mark.parametrize("priority, because", [("P0", ""), ("P1", ""), ("P1", "important"), ("P2", "soon")])
@pytest.mark.small
def test_add_of_an_urgent_entry_without_a_named_reason_is_refused(memory_editor, priority, because):
    """P0 and P1 are claimed by naming what makes them urgent, and no other word is one."""
    with pytest.raises(RefusedChangeError, match="--because"):
        _work(memory_editor, priority=priority, because=because)


@pytest.mark.small
def test_add_work_of_an_urgent_entry_writes_its_reason_to_the_detail_file(memory_editor, memory_store):
    """The reason stays with the entry, for the owner to check."""
    entry = _work(memory_editor, priority="P0", because="broken-gate")
    detail = memory_store.files.read_text(memory_store.detail_path(entry.ident))
    assert detail == "# B-1 Fix the step\n\n- Because: broken-gate\n"


@pytest.mark.small
def test_add_issue_of_an_urgent_entry_writes_its_reason_after_the_workaround(memory_editor, memory_store):
    """One detail file holds what a reader sees, does and why it is urgent."""
    entry = _issue(memory_editor, priority="P1", because="no-workaround")
    detail = memory_store.files.read_text(memory_store.detail_path(entry.ident))
    assert detail.endswith("- Workaround: none\n- Because: no-workaround\n")


def _refusing(store):
    """Returns an editor whose owner says no to every request."""
    return BacklogEditor(store, owner_allows=lambda _entry: False)


@pytest.mark.small
def test_add_the_owner_refuses_takes_no_id_and_writes_no_detail(memory_editor, memory_store):
    """A refused entry leaves the store as it was."""
    with pytest.raises(RefusedChangeError, match="owner"):
        _issue(_refusing(memory_store), priority="P2")
    assert not memory_store.files.is_file(memory_store.detail_path("B-1"))
    assert _work(memory_editor).ident == "B-1"


@pytest.mark.small
def test_add_without_a_permission_names_the_proposal(memory_store):
    """The refusal is what an agent passes on to the owner."""
    with pytest.raises(RefusedChangeError, match="Fix the step.*it passes.*--approved"):
        _work(_refusing(memory_store), priority="P3")


@pytest.mark.small
def test_add_with_the_owners_words_asks_nobody_and_keeps_them(memory_store):
    """The words stay with the entry, for the owner to check."""
    entry = _work(_refusing(memory_store), priority="P3", approved="yes, open it")
    detail = memory_store.files.read_text(memory_store.detail_path(entry.ident))
    assert detail == "# B-1 Fix the step\n\n- Approved: yes, open it\n"


@pytest.mark.parametrize("values, message", [
    (dict(priority="P1", because="blocks-work", approved="yes"), "P1 needs none"),
    (dict(priority="P2", approved="yes\n- Because: security"), "one line"),
])
@pytest.mark.small
def test_add_refuses_a_permission_that_is_not_needed_or_not_one_line(memory_editor, values, message):
    """A second line would write a fact the owner never gave."""
    with pytest.raises(RefusedChangeError, match=message):
        _work(memory_editor, **values)


@pytest.mark.small
def test_set_with_the_owners_words_lowers_the_entry_and_keeps_them(memory_editor, memory_store):
    """A lowered entry says who allowed it."""
    entry = _work(memory_editor, priority="P1", because="blocks-work")
    changed = _refusing(memory_store).set_value(entry.ident, "Pri", "P3", approved="lower it")
    detail = memory_store.files.read_text(memory_store.detail_path(entry.ident))
    assert (changed.priority, detail.splitlines()[-1]) == ("P3", "- Approved: lower it")


@pytest.mark.small
def test_add_of_an_urgent_entry_does_not_ask_the_owner(memory_store):
    """P0 and P1 are the agent's to open."""
    assert _work(_refusing(memory_store), priority="P1", because="blocks-work").ident == "B-1"


@pytest.mark.small
def test_set_lowering_an_entry_to_an_owners_priority_asks_the_owner(memory_editor, memory_store):
    """Opening as P1 and lowering it afterwards asks all the same."""
    entry = _work(memory_editor, priority="P1", because="blocks-work")
    with pytest.raises(RefusedChangeError, match="owner"):
        _refusing(memory_store).set_value(entry.ident, "Pri", "P3")
    assert memory_store.find(entry.ident).entry.priority == "P1"


@pytest.mark.small
def test_set_of_another_column_does_not_ask_the_owner(memory_editor, memory_store):
    """An entry the owner allowed is changed without asking again."""
    entry = _work(memory_editor, priority="P3")
    assert _refusing(memory_store).set_value(entry.ident, "Title", "Tidy it").title == "Tidy it"


@pytest.mark.parametrize(
    "origin, blocked_by",
    [("toolchain", "external: the fix from the toolchain"), ("sushiruntime B-4", "sushiruntime B-4")],
)
@pytest.mark.small
def test_add_issue_of_another_origin_blocks_on_that_origin(memory_editor, origin, blocked_by):
    """An entry that is not the repository's own waits on the fix from where it comes from."""
    entry = _issue(memory_editor, origin=origin)
    assert (entry.state, entry.blocked_by, entry.origin) == ("blocked", blocked_by, origin)


@pytest.mark.small
def test_add_reads_an_old_block_through_the_map(memory_editor, memory_store):
    """A block given with an ID from before B-<n> is written as the ID it took."""
    _work(memory_editor)
    memory_store.write_id_map(IdMap({"KI-7": "B-1"}))
    assert _work(memory_editor, blocked_by="KI-7").blocked_by == "B-1"


@pytest.mark.small
def test_add_with_blocked_by_makes_the_entry_blocked(memory_editor):
    """A block given at add sets the state."""
    _work(memory_editor)
    blocked = _work(memory_editor, blocked_by="B-1")
    assert blocked.state == "blocked"


@pytest.mark.parametrize(
    "changes", [{"title": "x" * 91}, {"area": "AUDIO"}], ids=["a broken title", "an unknown area"],
)
@pytest.mark.small
def test_add_refuses_what_is_wrong_without_writing_or_taking_a_number(memory_editor, changes):
    """A refused add writes nothing and takes no number."""
    with pytest.raises(RefusedChangeError):
        _work(memory_editor, **changes)
    assert _work(memory_editor).ident == "B-1"


@pytest.mark.small
def test_add_puts_a_bare_source_in_backticks(memory_editor):
    """A path given bare is written as the Source cell writes it."""
    entry = _work(memory_editor, source="docs/design/PHYSICS §3")
    assert entry.source == "`docs/design/PHYSICS` §3"


@pytest.mark.small
def test_set_changes_one_column(memory_editor, memory_store):
    """`set` rewrites one cell."""
    _work(memory_editor)
    memory_editor.set_value("B-1", "Pri", "P0", because="data-loss")
    assert memory_store.find("B-1").entry.priority == "P0"


@pytest.mark.small
def test_set_refuses_a_broken_value(memory_editor):
    """`set` keeps the rules: blocked needs a Blocked by."""
    _work(memory_editor)
    with pytest.raises(RefusedChangeError):
        memory_editor.set_value("B-1", "State", "blocked")


@pytest.mark.small
def test_set_state_away_from_blocked_lets_go_of_the_blocker(memory_editor, memory_store):
    """Leaving `blocked` clears Blocked by in the same change, which the two rules would otherwise forbid."""
    _work(memory_editor)
    _work(memory_editor, blocked_by="B-1")
    changed = memory_editor.set_value("B-2", "State", "open")
    assert (changed.state, changed.blocked_by) == ("open", "")
    assert memory_store.find("B-2").entry.blocked_by == ""


@pytest.mark.small
def test_close_reads_an_old_id_through_the_map(memory_editor, memory_store):
    """Closing by an ID from before B-<n> closes the entry it became and names the new ID."""
    _work(memory_editor)
    memory_store.write_id_map(IdMap({"KI-3": "B-1"}))
    closed = memory_editor.close("KI-3")
    assert closed.changelog_line == "- 2026-10-28 — physics: Fix the step (B-1)."


@pytest.mark.small
def test_close_refuses_an_entry_another_cites(memory_editor):
    """An entry another cites stays."""
    _work(memory_editor)
    _work(memory_editor, blocked_by="B-1")
    with pytest.raises(RefusedChangeError):
        memory_editor.close("B-1", commit="abc1234")


@pytest.mark.small
def test_close_returns_the_changelog_line(memory_editor):
    """The line to write names the date, the area, the title, the ID and the commit."""
    _work(memory_editor)
    closed = memory_editor.close("B-1", commit="abc1234")
    assert closed.changelog_line == "- 2026-10-28 — physics: Fix the step (B-1, `abc1234`)."


@pytest.mark.small
def test_close_without_a_commit_writes_the_id_alone(memory_editor):
    """A close made in the commit that does the work has no hash to name yet."""
    _work(memory_editor)
    closed = memory_editor.close("B-1")
    assert closed.changelog_line == "- 2026-10-28 — physics: Fix the step (B-1)."


@pytest.mark.small
def test_close_records_the_id_and_removes_the_entry(memory_editor, memory_store):
    """A closed ID stays in the ledger and the entry is gone."""
    _work(memory_editor)
    memory_editor.close("B-1", commit="abc1234")
    assert memory_store.ledger().is_closed("B-1")
    with pytest.raises(EntryNotFoundError):
        memory_store.find("B-1")


@pytest.mark.small
def test_close_takes_the_id_out_of_the_pins(memory_editor, memory_store):
    """A closed entry is no longer pinned."""
    _work(memory_editor)
    memory_editor.pin("B-1")
    memory_editor.close("B-1", commit="abc1234")
    assert memory_store.config().pins == ()


@pytest.mark.medium
def test_close_deletes_the_detail_file(editor, store):
    """Closing leaves no detail file behind."""
    _work(editor)
    store.write_detail("B-1", "# B-1\n")
    editor.close("B-1", commit="abc1234")
    assert not store.detail_path("B-1").exists()


@pytest.mark.small
def test_pin_refuses_a_decision(memory_editor):
    """Pins hold work an agent can take."""
    _work(memory_editor, state="decision")
    with pytest.raises(RefusedChangeError):
        memory_editor.pin("B-1")


@pytest.mark.small
def test_pin_at_a_position_keeps_the_place(memory_editor):
    """A pin given a position goes there, in the owner's order."""
    _work(memory_editor)
    _work(memory_editor)
    memory_editor.pin("B-1")
    assert memory_editor.pin("B-2", position=1) == ("B-2", "B-1")


@pytest.mark.small
def test_pin_refuses_an_eleventh_entry_when_the_pins_are_full(memory_editor):
    """The pins hold at most ten entries."""
    _pinned(memory_editor, K_PIN_CEILING)
    eleventh = _work(memory_editor)
    with pytest.raises(RefusedChangeError):
        memory_editor.pin(eleventh.ident)


@pytest.mark.small
def test_unpin_takes_the_id_out_of_the_pins(memory_editor):
    """The pins left are returned in their order."""
    _work(memory_editor)
    _work(memory_editor)
    memory_editor.pin("B-1")
    memory_editor.pin("B-2")
    assert memory_editor.unpin("B-2") == ("B-1",)


@pytest.mark.small
def test_unpin_of_an_unpinned_id_raises(memory_editor):
    """An ID that is not pinned is not found."""
    _work(memory_editor)
    with pytest.raises(EntryNotFoundError):
        memory_editor.unpin("B-1")


@pytest.mark.small
def test_move_puts_the_entry_in_the_other_area_and_returns_the_one_it_left(memory_editor, memory_store):
    """An entry moves to another area."""
    _work(memory_editor)
    assert memory_editor.move("B-1", "BUILD") == "PHYSICS"
    assert memory_store.find("B-1").area == "BUILD"


@pytest.mark.small
def test_merge_areas_moves_every_entry_and_drops_the_area(memory_editor, memory_store):
    """Merging moves them all and the emptied area leaves the configuration."""
    _work(memory_editor)
    _work(memory_editor, area="BUILD")
    assert memory_editor.merge_areas("PHYSICS", "BUILD") == 1
    assert memory_store.config().areas == ("PHYSICS",)
    assert sorted(entry.ident for entry in memory_store.entries()) == ["B-1", "B-2"]


@pytest.mark.small
def test_merge_areas_refuses_an_area_merged_into_itself(memory_editor):
    """An area is not merged into itself."""
    with pytest.raises(RefusedChangeError):
        memory_editor.merge_areas("PHYSICS", "PHYSICS")


@pytest.mark.small
def test_merge_areas_deletes_the_file_of_the_emptied_area(memory_editor, memory_store):
    """The emptied area's file is gone from the store's files."""
    memory_editor.merge_areas("PHYSICS", "BUILD")
    assert not memory_store.files.exists(memory_store.area_path("BUILD"))


@pytest.mark.parametrize("name", ["Rendering", "BUILD"], ids=["out of shape", "taken"])
@pytest.mark.small
def test_add_area_refuses_a_name_out_of_shape_and_a_taken_one(memory_editor, name):
    """Areas are upper case words joined by _, each once."""
    with pytest.raises(RefusedChangeError):
        memory_editor.add_area(name)


@pytest.mark.small
def test_add_area_returns_the_areas_sorted(memory_editor):
    """The areas come back in order."""
    assert memory_editor.add_area("AUDIO") == ("AUDIO", "BUILD", "PHYSICS")


@pytest.mark.small
def test_set_refuses_raising_an_entry_to_p0_with_no_reason(memory_editor, memory_store):
    """P0 and P1 say why on every path, not only when added."""
    entry = _work(memory_editor)
    with pytest.raises(RefusedChangeError, match="--because"):
        memory_editor.set_value(entry.ident, "Pri", "P0")
    assert memory_store.find(entry.ident).entry.priority == "P2"


@pytest.mark.small
def test_set_writes_the_reason_into_the_detail_file_in_place_of_the_old_one(memory_editor, memory_store):
    """The detail file holds one reason, the latest, beside the facts it already had."""
    entry = _issue(memory_editor, priority="P1", because="no-workaround")
    memory_editor.set_value(entry.ident, "Pri", "P0", because="security")
    detail = memory_store.read_detail(entry.ident)
    assert detail.endswith("- Workaround: none\n- Because: security\n")
    assert detail.count("- Because:") == 1


@pytest.mark.parametrize("grounds", [dict(because="regression"), dict(approved="yes")])
@pytest.mark.small
def test_set_refuses_a_reason_or_a_permission_with_another_column(memory_editor, grounds):
    """Both belong to a priority."""
    entry = _work(memory_editor)
    with pytest.raises(RefusedChangeError, match="go with Pri"):
        memory_editor.set_value(entry.ident, "Title", "Tidy it", **grounds)
