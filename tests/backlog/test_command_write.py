# test_command_write.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the `backlog` commands that change the store: what each prints and what reaches the caller."""

from __future__ import annotations

import pytest

from sushicore.backlog import BacklogError

pytestmark = pytest.mark.medium


def test_add_work_prints_the_new_id(store, invoke):
    """`add work` prints the ID the entry took."""
    code, lines = invoke(store.root, "add", "work", "--area", "PHYSICS", "--priority", "P1",
                         "--because", "broken-gate", "--title", "Fix the step", "--done-when", "it passes")
    assert (code, lines) == (0, ["B-1"])


def test_close_prints_the_changelog_line(editor, store, invoke):
    """Closing prints the line to write."""
    editor.add_work(area="BUILD", priority="P2", title="Fix the gate", done_when="it passes")
    code, lines = invoke(store.root, "close", "B-1", "--commit", "abc1234")
    assert code == 0 and lines[0].endswith("(B-1, `abc1234`).")


def test_close_without_a_commit_prints_the_line_with_the_id_alone(editor, store, invoke):
    """`close` needs no commit, so it can run in the commit that does the work."""
    editor.add_work(area="BUILD", priority="P2", title="Fix the gate", done_when="it passes")
    code, lines = invoke(store.root, "close", "B-1")
    assert code == 0 and lines[0].endswith("(B-1).")


def test_add_issue_prints_the_new_id_and_writes_its_detail(store, invoke):
    """`add issue` prints the ID the entry took and writes the symptom and workaround beside it."""
    code, lines = invoke(store.root, "add", "issue", "--area", "BUILD", "--origin", "toolchain",
                         "--priority", "P2", "--title", "The link fails", "--done-when", "the fix is taken",
                         "--symptom", "link.exe exits 1120", "--workaround", "none")
    assert (code, lines, store.detail_path("B-1").is_file()) == (0, ["B-1"], True)


def test_add_issue_without_a_priority_is_refused(store, invoke):
    """A priority is never assumed, so the owner sees every P2 and P3 that is asked for."""
    code, _ = invoke(store.root, "add", "issue", "--area", "BUILD", "--title", "The link fails",
                     "--done-when", "the fix is taken", "--symptom", "exits 1120", "--workaround", "none")
    assert (code, store.detail_path("B-1").is_file()) == (2, False)


@pytest.mark.parametrize("priority", ["P2", "P3"])
def test_add_work_the_owner_refuses_writes_nothing(store, invoke, priority):
    """A P2 or P3 entry is opened only when the owner says yes to it."""
    with pytest.raises(BacklogError, match="owner"):
        invoke(store.root, "add", "work", "--area", "BUILD", "--priority", priority, "--title", "Tidy",
               "--done-when", "it is tidy", owner=lambda _entry, _root: False)
    assert store.entries() == []


@pytest.mark.parametrize("kind, extra", [
    ("work", ()), ("issue", ("--symptom", "it is untidy", "--workaround", "none")),
])
def test_add_with_approved_opens_the_entry_without_asking(store, invoke, kind, extra):
    """An agent records the answer the owner gave in the conversation."""
    code, lines = invoke(store.root, "add", kind, "--area", "BUILD", "--priority", "P3", "--title", "Tidy",
                         "--done-when", "it is tidy", "--approved", "go ahead", *extra,
                         owner=lambda _entry, _root: False)
    assert (code, lines) == (0, ["B-1"])
    assert "- Approved: go ahead" in store.detail_path("B-1").read_text(encoding="utf-8")


def test_set_with_approved_lowers_the_priority_without_asking(editor, store, invoke):
    """`set` takes the permission the same way."""
    editor.add_work(area="BUILD", priority="P1", because="blocks-work", title="Fix the gate", done_when="it passes")
    code, _ = invoke(store.root, "set", "B-1", "Pri", "P2", "--approved", "it can wait",
                     owner=lambda _entry, _root: False)
    assert (code, store.find("B-1").entry.priority) == (0, "P2")


def test_add_asks_the_owner_about_the_entry_and_its_repository(store, invoke):
    """The owner is shown which entry is asked for and where."""
    asked = []
    invoke(store.root, "add", "work", "--area", "BUILD", "--priority", "P3", "--title", "Tidy",
           "--done-when", "it is tidy", owner=lambda entry, root: not asked.append((entry.title, root)))
    assert asked == [("Tidy", store.root)]


def test_migrate_refuses_a_store_that_holds_b_already(store):
    """A store written with B-<n> has nothing to migrate, and the refusal reaches the caller."""
    from click.testing import CliRunner

    from sushicore.backlog.__main__ import build_command

    result = CliRunner().invoke(build_command(store.root), ["migrate"])
    assert isinstance(result.exception, BacklogError)


def test_renumber_says_it_rewrote_the_counters_and_the_index_when_no_id_is_shared(store, invoke):
    """With no shared ID the command still rewrites `ids.toml` and the index, and says so."""
    code, lines = invoke(store.root, "renumber")
    assert (code, lines[0], lines[-1].startswith("ids.toml and README.md")) == (0, "no ID is shared", True)


def test_a_refused_change_reaches_the_caller_as_the_backlog_error(store, invoke):
    """The group lets a BacklogError out, for the CLI's entry point to print."""
    with pytest.raises(BacklogError):
        invoke(store.root, "add", "work", "--area", "AUDIO", "--priority", "P1",
               "--title", "Fix it", "--done-when", "it passes")
