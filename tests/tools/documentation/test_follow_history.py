# test_follow_history.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that reading a range of commits at once gives the rule what reading them one by one does."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sushicore.tools.commits.history import K_RECORD, git
from sushicore.tools.documentation import docs_follow, follow_history
from sushicore.tools.documentation.docs_follow import Change
from sushicore.tools.documentation.follow_history import RawChange, parse_raw, tree_with

K_NONE = "0" * 40


class TestParseRaw(unittest.TestCase):
    """Covers the lines git writes for each kind of change."""
    K_TEST_SIZE = "small"

    def test_a_side_without_the_file_is_empty(self) -> None:
        found = parse_raw(f"{K_RECORD}c1\n\n:000000 100644 {K_NONE} aa A\tnew.md\n"
                          f":100644 000000 bb {K_NONE} D\told.md\n")
        self.assertEqual(found["c1"], (RawChange(Change("A", "new.md"), "", "aa"),
                                       RawChange(Change("D", "old.md"), "bb", "")))

    def test_a_rename_holds_both_paths(self) -> None:
        found = parse_raw(f"{K_RECORD}c1\n\n:100644 100644 aa bb R090\told.md\tnew.md\n")
        self.assertEqual(found["c1"], (RawChange(Change("R", "new.md", "old.md"), "aa", "bb"),))

    def test_a_commit_that_changes_nothing_has_no_change(self) -> None:
        self.assertEqual(parse_raw(f"{K_RECORD}c1\n{K_RECORD}c2\n"), {"c1": (), "c2": ()})


class TestTreeWith(unittest.TestCase):
    """Covers the tree of a commit made from that of its parent."""
    K_TEST_SIZE = "small"

    def test_each_kind_of_change_is_put_in(self) -> None:
        tree = {"kept": "1", "edited": "2", "gone": "3", "old": "4"}
        found = tree_with(tree, [RawChange(Change("M", "edited"), "2", "5"),
                                 RawChange(Change("D", "gone"), "3", ""),
                                 RawChange(Change("R", "new", "old"), "4", "6"),
                                 RawChange(Change("A", "added"), "", "7")])
        self.assertEqual(found, {"kept": "1", "edited": "5", "new": "6", "added": "7"})
        self.assertEqual(len(tree), 4)


class TestFollowsSince(unittest.TestCase):
    """Reads a temporary git repository with a branch, a rename and a deletion."""
    K_TEST_SIZE = "medium"

    def setUp(self) -> None:
        self._folder = tempfile.TemporaryDirectory()
        self.addCleanup(self._folder.cleanup)
        self.root = Path(self._folder.name)
        self._git("init", "-q", "-b", "main")
        self._write("docs/GUIDE.md", "# Guide\n\n**Describes:** `src/a.py`\n" + "A line.\n" * 9)
        self._write("src/a.py", "x = 1\n")
        self._commit("start")
        self.base = self._git("rev-parse", "HEAD").strip()
        self._git("checkout", "-q", "-b", "side")
        self._write("side/b.py", "b = 1\n")
        self._commit("a branch")
        self._git("checkout", "-q", "main")
        self._write("src/a.py", "x = 2\n")
        self._commit("change a")
        self._git("merge", "-q", "--no-ff", "-m", "merge", "side")
        self._git("mv", "docs/GUIDE.md", "docs/MANUAL.md")
        self._commit("rename the page")
        self._git("rm", "-q", "src/a.py")
        self._write("docs/MANUAL.md", "# Manual\n")
        self._commit("remove a")

    def _git(self, *arguments: str) -> str:
        identity = ["-c", "user.name=Test", "-c", "user.email=test@example.com",
                    "-c", "commit.gpgsign=false", "-c", "maintenance.auto=false"]
        return subprocess.run(["git", "-C", str(self.root), *identity, *arguments],
                              check=True, capture_output=True, text=True).stdout

    def _write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="")

    def _commit(self, message: str) -> None:
        self._git("add", "-A")
        self._git("commit", "-q", "-m", message)

    def test_a_range_presents_what_its_commits_present_one_by_one(self) -> None:
        found = follow_history.follows_since(self.root, self.base)
        self.assertEqual(len(found), 4)
        for commit, follow in found:
            changes = docs_follow.parse_changes(git(
                self.root, "diff-tree", "-r", "--name-status", "-M", "--no-commit-id",
                commit.parent, commit.sha) or "")
            self.assertEqual(follow, docs_follow.read_follow(
                self.root, changes, commit.message, commit.parent, commit.sha))

    def test_the_git_calls_do_not_grow_with_the_commits(self) -> None:
        def calls() -> int:
            docs_follow.K_PAGE_CACHE.clear()
            with mock.patch.object(subprocess, "run", wraps=subprocess.run) as run:
                follow_history.follows_since(self.root, self.base)
            return run.call_count

        before = calls()
        for number in range(2):
            self._write("src/c.py", f"c = {number}\n")
            self._commit(f"change c {number}")
        self.assertEqual(calls(), before)


if __name__ == "__main__":
    unittest.main()
