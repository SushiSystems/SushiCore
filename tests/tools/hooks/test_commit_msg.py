# test_commit_msg.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the commit-msg hook: its decision on values in memory, and the hook itself once on a real repository."""

from __future__ import annotations

import contextlib
import io
import os
import unittest
from pathlib import Path
from unittest import mock


from sushicore.tools.documentation import docs_follow, tooling_bridge  # noqa: E402
from sushicore.tools.documentation.docs_follow import Change, Follow  # noqa: E402
from sushicore.tools.hooks import commit_msg  # noqa: E402
from sushicore.tools.hooks.commit_msg import commit_problems, is_amend, is_merge, refusal_lines, strip_comments  # noqa: E402
from tests.tools.repo_builder import Repo  # noqa: E402

K_GOOD = "fix(a): a thing\n"
K_PAGE = "# Guide\n\n**Describes:** `src/a.py`\n\nText.\n"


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
        self.assertEqual(strip_comments("fix(a): a\n# comment\n\nBody.\n#last\n"), "fix(a): a\n\nBody.")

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
    """Covers the decision on a message and the staged change."""

    K_TEST_SIZE = "small"

    def test_a_subject_in_form_with_nothing_staged_that_a_page_describes_passes(self) -> None:
        self.assertEqual(commit_problems(K_GOOD, None), [])

    def test_a_subject_out_of_form_is_refused(self) -> None:
        problems = commit_problems("mended it\n", None)
        self.assertEqual(problems, ["the subject 'mended it' is not 'type(scope): sentence'"])

    def test_a_staged_change_without_its_page_is_refused(self) -> None:
        problems = commit_problems(K_GOOD, _follow(K_GOOD))
        self.assertEqual(len(problems), 1)
        self.assertIn("docs/GUIDE.md describes src/a.py", problems[0])

    def test_the_page_staged_with_the_change_passes(self) -> None:
        self.assertEqual(commit_problems(K_GOOD, _follow(K_GOOD, page_changed=True)), [])

    def test_the_faults_of_the_subject_come_before_the_faults_of_the_pages(self) -> None:
        problems = commit_problems("mended it\n", _follow("mended it\n"))
        self.assertEqual(len(problems), 2)
        self.assertIn("the subject 'mended it'", problems[0])
        self.assertIn("docs/GUIDE.md describes", problems[1])

    def test_each_problem_is_printed_on_a_line_of_its_own(self) -> None:
        self.assertEqual(refusal_lines(["one", "two"]), ["commit refused: one", "commit refused: two"])
        self.assertEqual(refusal_lines([]), [])


class HookTest(unittest.TestCase):
    """Runs the hook on a real repository: the index, the parent it judges against and the exit code."""

    K_TEST_SIZE = "medium"

    def setUp(self) -> None:
        self.repo = Repo()
        self.addCleanup(self.repo.close)
        self.repo.write("docs/backlog/GENERAL.md", "| ID | Pri |\n| --- | --- |\n| B-1 | P1 |\n")
        self.repo.write("docs/GUIDE.md", K_PAGE)
        self.repo.write("src/a.py", "x = 1\n")
        self.base = self.repo.commit("first").sha

    def _run(self, message: str) -> tuple[int, str]:
        """Runs the hook with the pages required from the first commit."""
        path = self.repo.root / "MESSAGE"
        path.write_text(message, encoding="utf-8")
        errors = io.StringIO()
        previous = Path.cwd()
        os.chdir(self.repo.root)
        try:
            with (mock.patch.object(docs_follow, "K_SINCE", self.base),
                  mock.patch.object(tooling_bridge, "K_PACKAGE", ""),
                  contextlib.redirect_stderr(errors)):
                code = commit_msg.main([str(path)])
        finally:
            os.chdir(previous)
        return code, errors.getvalue()

    def _head_date(self) -> str:
        """Returns HEAD's author date as git gives it to an amend of HEAD."""
        return "@" + self.repo.git("log", "-1", "--format=%ad", "--date=raw", "HEAD").strip()

    def test_the_hook_refuses_a_staged_change_without_its_page(self) -> None:
        self.repo.write("src/a.py", "x = 2\n")
        self.repo.git("add", "-A")
        code, errors = self._run("fix(a): change a\n")
        self.assertEqual(code, 1)
        self.assertIn("commit refused: docs/GUIDE.md describes src/a.py", errors)

    def test_the_hook_accepts_a_change_with_its_page_and_no_backlog_entry(self) -> None:
        self.repo.write("src/a.py", "x = 2\n")
        self.repo.write("docs/GUIDE.md", K_PAGE + "More.\n")
        self.repo.git("add", "-A")
        self.assertEqual(self._run("fix(a): change a\n\n# Please enter the message\n"), (0, ""))

    def test_the_hook_accepts_a_change_and_names_the_entry_it_leaves_open(self) -> None:
        self.repo.write("docs/backlog/backlog.toml", '[backlog]\nareas = ["CODE"]\n')
        self.repo.write("docs/backlog/CODE.md", "# Code\n\n"
                        "| ID | Pri | State | Title | Done when | Blocked by | Source | Origin | Opened |\n"
                        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
                        "| B-7 | P2 | open | Split a | a is split |  | `src/a.py` |  | 2026-01-01 |\n")
        self.repo.write("src/a.py", "x = 2\n")
        self.repo.write("docs/GUIDE.md", K_PAGE + "More.\n")
        self.repo.git("add", "-A")
        code, errors = self._run("fix(a): change a\n")
        self.assertEqual(code, 0)
        self.assertIn("B-7 Split a", errors)

    def test_the_hook_accepts_a_fix_and_lists_what_it_takes_from_the_tests(self) -> None:
        self.repo.write("tests/test_a.py", "def test_one():\n    assert 1 < 2\n    assert 2 < 3\n")
        self.repo.commit("second")
        self.repo.write("tests/test_a.py", "def test_one():\n    assert 1 < 2\n")
        self.repo.git("add", "-A")
        code, errors = self._run("fix(a): change a\n")
        self.assertEqual(code, 0)
        self.assertIn("test_one had 2 assertions and has 1", errors)
        self.assertNotIn("test_one", self._run("test(a): change a\n")[1])

    def test_the_hook_accepts_a_merge(self) -> None:
        self.assertEqual(self._run("Merge branch 'x'\n"), (0, ""))

    def test_a_commit_given_the_date_of_an_older_head_is_an_amend(self) -> None:
        date = self._head_date()
        later = float(date.lstrip("@").split()[0]) + 60
        self.assertTrue(is_amend(self.repo.root, {"GIT_AUTHOR_DATE": date}, later))

    def test_a_new_commit_in_the_second_of_its_parent_is_not_an_amend(self) -> None:
        date = self._head_date()
        now = float(date.lstrip("@").split()[0])
        self.assertFalse(is_amend(self.repo.root, {"GIT_AUTHOR_DATE": date}, now))

    def test_a_commit_without_a_given_date_is_not_an_amend(self) -> None:
        self.assertFalse(is_amend(self.repo.root, {}))


if __name__ == "__main__":
    unittest.main()
