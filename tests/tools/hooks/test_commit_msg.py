# test_commit_msg.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the commit-msg hook: its decision on values in memory, and the hook itself once on a real repository."""

from __future__ import annotations

import contextlib
import io
import os
import shutil
import sys
import unittest
from pathlib import Path
from unittest import mock


from sushicore.tools.commits import check_backlog_trailer  # noqa: E402
from sushicore.tools.documentation import docs_follow, tooling_bridge  # noqa: E402
from sushicore.tools.documentation.docs_follow import Change, Follow, PageFacts  # noqa: E402
from sushicore.tools.hooks import commit_msg  # noqa: E402
from sushicore.tools.hooks.commit_msg import commit_problems, is_merge, refusal_lines, strip_comments  # noqa: E402
from tests.tools.repo_builder import Repo, without_commit_dates  # noqa: E402

K_PATTERN = r"(?:B|RW|KI)-[0-9]+"
K_KNOWN = frozenset({"B-1", "B-22"})
K_GOOD = "fix(a): a thing\n\nBacklog: B-1\n"
K_PAGE = "# Guide\n\n**Describes:** `src/a.py`\n\nText.\n"
K_TABLE_SIBLING = "| ID | Pri |\n| --- | --- |\n| B-9 | P1 |\n"


def _follow(message: str, page_changed: bool = False) -> Follow:
    """Returns a staged change of src/a.py, with the page that describes it staged too when asked."""
    changes = [Change("M", "src/a.py")]
    if page_changed:
        changes.append(Change("M", "docs/GUIDE.md"))
    return Follow(
        changes=tuple(changes),
        message=message,
        ignored=(),
        pages=(docs_follow.page_facts("docs/GUIDE.md", K_PAGE),),
        versions=(),
        tree_before=frozenset({"src/a.py", "docs/GUIDE.md"}),
        tree_after=frozenset({"src/a.py", "docs/GUIDE.md"}),
    )


class MessageTest(unittest.TestCase):
    """Covers reading the text of a message file."""

    K_TEST_SIZE = "small"

    def test_git_comment_lines_are_removed(self) -> None:
        self.assertEqual(strip_comments("fix(a): a\n# comment\n\nBacklog: B-1\n#last\n"), "fix(a): a\n\nBacklog: B-1")

    def test_a_hash_inside_a_line_stays(self) -> None:
        self.assertEqual(strip_comments("fix(a): a # b\n"), "fix(a): a # b")

    def test_a_message_that_opens_with_merge_is_a_merge(self) -> None:
        self.assertTrue(is_merge("Merge branch 'x'"))
        self.assertFalse(is_merge("fix(a): merge two lists"))
        self.assertFalse(is_merge("Merged"))


class UsageTest(unittest.TestCase):
    """Covers the arguments the hook takes."""

    K_TEST_SIZE = "small"

    def test_wants_exactly_one_argument(self) -> None:
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            self.assertEqual(commit_msg.main([]), 1)
            self.assertEqual(commit_msg.main(["a", "b"]), 1)
        self.assertEqual(errors.getvalue(), "usage: commit_msg.py MESSAGE_FILE\n" * 2)


class CommitProblemsTest(unittest.TestCase):
    """Covers the decision on a message, the IDs open for it and the staged change."""

    K_TEST_SIZE = "small"

    def test_a_commit_with_an_open_id_and_nothing_staged_that_a_page_describes_passes(self) -> None:
        self.assertEqual(commit_problems(K_GOOD, K_KNOWN, K_PATTERN, None), [])

    def test_a_message_without_the_line_is_refused(self) -> None:
        problems = commit_problems("fix(a): a thing\n", K_KNOWN, K_PATTERN, None)
        self.assertEqual(len(problems), 1)
        self.assertIn("no `Backlog:` line", problems[0])

    def test_an_id_that_is_not_open_is_refused(self) -> None:
        problems = commit_problems("fix(a): a\n\nBacklog: B-9\n", K_KNOWN, K_PATTERN, None)
        self.assertEqual(len(problems), 1)
        self.assertIn("B-9", problems[0])

    def test_the_shape_of_an_id_is_the_pattern_given(self) -> None:
        self.assertEqual(commit_problems("fix(a): x\n\nBacklog: TASK-7\n", frozenset({"TASK-7"}), r"TASK-[0-9]+", None), [])
        self.assertIn("not a backlog ID", commit_problems(K_GOOD, K_KNOWN, r"TASK-[0-9]+", None)[0])

    def test_a_subject_out_of_form_is_refused(self) -> None:
        problems = commit_problems("mended it\n\nBacklog: B-1\n", K_KNOWN, K_PATTERN, None)
        self.assertEqual(problems, ["the subject 'mended it' is not 'type(scope): sentence'"])

    def test_nothing_is_required_of_the_line_when_no_base_is_set(self) -> None:
        self.assertEqual(commit_problems("fix(a): a thing\n", None, K_PATTERN, None), [])

    def test_a_staged_change_without_its_page_is_refused(self) -> None:
        problems = commit_problems(K_GOOD, K_KNOWN, K_PATTERN, _follow(K_GOOD))
        self.assertEqual(len(problems), 1)
        self.assertIn("docs/GUIDE.md describes src/a.py", problems[0])

    def test_the_page_staged_with_the_change_passes(self) -> None:
        self.assertEqual(commit_problems(K_GOOD, K_KNOWN, K_PATTERN, _follow(K_GOOD, page_changed=True)), [])

    def test_the_page_is_judged_even_when_no_line_is_required(self) -> None:
        problems = commit_problems("fix(a): a\n", None, K_PATTERN, _follow("fix(a): a\n"))
        self.assertEqual(len(problems), 1)
        self.assertIn("docs/GUIDE.md describes", problems[0])

    def test_the_faults_of_the_line_come_before_the_faults_of_the_pages(self) -> None:
        problems = commit_problems("fix(a): a\n", K_KNOWN, K_PATTERN, _follow("fix(a): a\n"))
        self.assertEqual(len(problems), 2)
        self.assertIn("no `Backlog:` line", problems[0])
        self.assertIn("docs/GUIDE.md describes", problems[1])

    def test_each_problem_is_printed_on_a_line_of_its_own(self) -> None:
        self.assertEqual(refusal_lines(["one", "two"]), ["commit refused: one", "commit refused: two"])
        self.assertEqual(refusal_lines([]), [])


class HookTest(unittest.TestCase):
    """Runs the hook on a real repository: the index, the backlog on disk and at HEAD, and the exit code."""

    K_TEST_SIZE = "medium"

    def setUp(self) -> None:
        self.repo = Repo()
        self.addCleanup(self.repo.close)
        self.repo.write("docs/backlog/GENERAL.md", "| ID | Pri |\n| --- | --- |\n| B-1 | P1 |\n")
        self.repo.write("docs/GUIDE.md", K_PAGE)
        self.repo.write("src/a.py", "x = 1\n")
        self.base = self.repo.commit("first").sha

    def _run(
        self, message: str, environ: dict[str, str] | None = None, now: float | None = None,
    ) -> tuple[int, str]:
        """Runs the hook; *environ* is what git adds for it, and *now* the clock it reads."""
        path = self.repo.root / "MESSAGE"
        path.write_text(message, encoding="utf-8")
        errors = io.StringIO()
        previous = Path.cwd()
        os.chdir(self.repo.root)
        clock = mock.patch.object(commit_msg.time, "time", return_value=now) if now is not None else contextlib.nullcontext()
        try:
            with (mock.patch.object(check_backlog_trailer, "K_SINCE", self.base),
                  mock.patch.object(docs_follow, "K_SINCE", self.base),
                  mock.patch.object(tooling_bridge, "K_PACKAGE", ""),
                  mock.patch.dict(os.environ, {**without_commit_dates(), **(environ or {})}, clear=True),
                  clock,
                  contextlib.redirect_stderr(errors)):
                code = commit_msg.main([str(path)])
        finally:
            os.chdir(previous)
        return code, errors.getvalue()

    def _close_ab1_in_a_commit(self) -> dict[str, str]:
        """Commits the removal of B-1 and returns the environment git gives an amend of that commit."""
        self.repo.write("docs/backlog/GENERAL.md", "| ID | Pri |\n| --- | --- |\n")
        self.repo.commit("fix(a): close it\n\nBacklog: B-1\n")
        date = self.repo.git("log", "-1", "--format=%ad", "--date=raw", "HEAD").strip()
        return {"GIT_AUTHOR_DATE": f"@{date}"}

    def test_the_hook_refuses_an_id_the_parent_closed_in_an_ordinary_commit(self) -> None:
        self._close_ab1_in_a_commit()
        self.repo.write("src/a.py", "x = 2\n")
        self.repo.write("docs/GUIDE.md", K_PAGE + "More.\n")
        self.repo.git("add", "-A")
        code, errors = self._run("fix(a): again\n\nTests: none (the hook test)\nBacklog: B-1\n")
        self.assertEqual(code, 1)
        self.assertIn("B-1", errors)

    def test_the_hook_judges_an_amend_against_the_parent_of_the_commit_it_replaces(self) -> None:
        amend = self._close_ab1_in_a_commit()
        self.repo.git("add", "-A")
        later = float(amend["GIT_AUTHOR_DATE"].lstrip("@").split()[0]) + 60
        message = "fix(a): close it, reworded\n\nTests: none (the hook test)\nBacklog: B-1\n"
        self.assertEqual(self._run(message, amend, later), (0, ""))

    def test_a_new_commit_in_the_second_of_its_parent_is_not_an_amend(self) -> None:
        same_second = self._close_ab1_in_a_commit()
        self.repo.write("src/a.py", "x = 2\n")
        self.repo.write("docs/GUIDE.md", K_PAGE + "More.\n")
        self.repo.git("add", "-A")
        now = float(same_second["GIT_AUTHOR_DATE"].lstrip("@").split()[0])
        code, _ = self._run("fix(a): again\n\nTests: none (the hook test)\nBacklog: B-1\n", same_second, now)
        self.assertEqual(code, 1)

    def test_the_hook_accepts_an_entry_of_a_sibling_that_holds_it_and_refuses_one_that_does_not(self) -> None:
        sibling = self.repo.root.parent / f"{self.repo.root.name}_sibling"
        (sibling / "docs" / "backlog").mkdir(parents=True)
        (sibling / "docs" / "backlog" / "GENERAL.md").write_text(K_TABLE_SIBLING, encoding="utf-8")
        self.addCleanup(shutil.rmtree, sibling, ignore_errors=True)
        self.repo.write("src/a.py", "x = 2\n")
        self.repo.write("docs/GUIDE.md", K_PAGE + "More.\n")
        self.repo.git("add", "-A")
        name = sibling.name
        accepted = self._run(f"fix(a): change a\n\nTests: none (the hook test)\nBacklog: {name} B-9\n")
        refused = self._run(f"fix(a): change a\n\nTests: none (the hook test)\nBacklog: {name} B-8\n")
        self.assertEqual((accepted, refused[0]), ((0, ""), 1))
        self.assertIn(f"not an open entry of {name}", refused[1])

    def test_the_hook_refuses_a_staged_change_without_its_page(self) -> None:
        self.repo.write("src/a.py", "x = 2\n")
        self.repo.git("add", "-A")
        code, errors = self._run("fix(a): change a\n\nBacklog: B-1\n")
        self.assertEqual(code, 1)
        self.assertIn("commit refused: docs/GUIDE.md describes src/a.py", errors)

    def test_the_hook_accepts_a_backlog_line_with_an_open_id_and_a_staged_page(self) -> None:
        self.repo.write("src/a.py", "x = 2\n")
        self.repo.write("docs/GUIDE.md", K_PAGE + "More.\n")
        self.repo.write("docs/backlog/GENERAL.md", "| ID | Pri |\n| --- | --- |\n| B-1 | P1 |\n| B-30 | P1 |\n")
        self.repo.git("add", "-A")
        self.assertEqual(self._run("fix(a): change a\n\nTests: none (the hook test)\nBacklog: B-30\n# Please enter the message\n"), (0, ""))

    def test_the_hook_refuses_a_message_without_the_line(self) -> None:
        self.assertEqual(self._run("fix(a): change a\n")[0], 1)

    def test_the_hook_accepts_a_merge(self) -> None:
        self.assertEqual(self._run("Merge branch 'x'\n"), (0, ""))


class NamedIdsTest(unittest.TestCase):
    """Covers the IDs of this repository a `Backlog:` line names."""

    K_TEST_SIZE = "small"

    def test_names_the_local_ids_and_leaves_out_a_sibling(self) -> None:
        """A sibling's entry is written `<repository> <ID>`, so it is not an entry of this backlog."""
        found = commit_msg.named_ids("fix(a): a\n\nBacklog: RW-1, RW-2, sushicore RW-3\n")
        self.assertEqual(found, frozenset({"RW-1", "RW-2"}))

    def test_a_none_line_names_nothing(self) -> None:
        """`none (<reason>)` names no entry."""
        self.assertEqual(commit_msg.named_ids("fix(a): a\n\nBacklog: none (typo)\n"), frozenset())


class AdmissionHookTest(unittest.TestCase):
    """Runs the hook on a repository whose store the backlog commands wrote, with B-1 on src/a.py.

    The repository's settings name `B-<n>` in `K_BACKLOG_ID_PATTERN`, with the IDs from before it.
    """

    K_TEST_SIZE = "medium"

    def setUp(self) -> None:
        from sushicore.backlog import BacklogEditor, BacklogStore

        self.repo = Repo()
        self.addCleanup(self.repo.close)
        self.editor = BacklogEditor(BacklogStore(self.repo.root))
        self.editor.add_area("GENERAL")
        self.editor.add_work(
            area="GENERAL", priority="P2", title="Fix a", done_when="it passes", source="src/a.py")
        self.repo.write("src/a.py", "x = 1\n")
        self.base = self.repo.commit("first").sha

    def _run(self, message: str) -> tuple[int, str]:
        """Stages everything and runs the hook with the `Backlog:` line required and the pages left alone."""
        self.repo.git("add", "-A")
        path = self.repo.root / "MESSAGE"
        path.write_text(message, encoding="utf-8")
        errors = io.StringIO()
        previous = Path.cwd()
        os.chdir(self.repo.root)
        try:
            with (mock.patch.object(check_backlog_trailer, "K_SINCE", self.base),
                  mock.patch.object(check_backlog_trailer, "K_ID_PATTERN", K_PATTERN),
                  mock.patch.object(docs_follow, "K_SINCE", ""),
                  mock.patch.object(tooling_bridge, "K_PACKAGE", "sushicore"),
                  mock.patch.dict(os.environ, without_commit_dates(), clear=True),
                  contextlib.redirect_stderr(errors)):
                code = commit_msg.main([str(path)])
        finally:
            os.chdir(previous)
        return code, errors.getvalue()

    def test_the_hook_refuses_a_change_to_the_source_of_an_entry_it_neither_closes_nor_names(self) -> None:
        self.repo.write("src/a.py", "x = 2\n")
        code, errors = self._run("fix(a): change a\n\nTests: none (the hook test)\nBacklog: none (a test)\n")
        self.assertEqual(code, 1)
        self.assertIn("changes the Source of B-1 (Fix a)", errors)

    def test_the_hook_accepts_a_change_that_names_the_entry(self) -> None:
        self.repo.write("src/a.py", "x = 2\n")
        self.assertEqual(self._run("fix(a): change a\n\nTests: none (the hook test)\nBacklog: B-1\n"), (0, ""))

    def test_the_hook_accepts_an_old_id_the_id_map_gives_to_the_entry(self) -> None:
        from sushicore.backlog import BacklogStore, IdMap

        BacklogStore(self.repo.root).write_id_map(IdMap({"KI-7": "B-1"}))
        self.repo.write("src/a.py", "x = 2\n")
        self.assertEqual(self._run("fix(a): change a\n\nTests: none (the hook test)\nBacklog: KI-7\n"), (0, ""))

    def test_the_hook_accepts_the_new_id_of_an_entry_the_parent_held_under_its_old_one(self) -> None:
        area = self.repo.root / "docs" / "backlog" / "GENERAL.md"
        migrated = area.read_text(encoding="utf-8")
        area.write_text(migrated.replace("| B-1 |", "| RW-1 |"), encoding="utf-8")
        self.repo.commit("before the move")
        area.write_text(migrated, encoding="utf-8")
        self.editor.close("B-1")
        self.assertEqual(self._run("docs(a): close a\n\nTests: none (the hook test)\nBacklog: B-1\n"), (0, ""))

    def test_the_hook_refuses_a_fourth_entry_opened_on_a_file_the_commit_changes(self) -> None:
        self.repo.write("src/a.py", "x = 2\n")
        for number in range(4):
            self.editor.add_work(
                area="GENERAL", priority="P3", title=f"Finish a, part {number}", done_when="it passes",
                source="src/a.py")
        code, errors = self._run("fix(a): change a\n\nTests: none (the hook test)\nBacklog: B-1\n")
        self.assertEqual(code, 1)
        self.assertIn("this commit opens 4 entries on files it changes", errors)


if __name__ == "__main__":
    unittest.main()
