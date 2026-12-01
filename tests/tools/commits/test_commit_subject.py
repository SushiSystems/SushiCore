# test_commit_subject.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the decision of tools/commits/commit_subject.py on commit messages held in memory."""

from __future__ import annotations

import unittest

from sushicore.tools.commits.commit_subject import subject_problems


class SubjectFormTest(unittest.TestCase):
    """Covers the form `type(scope): sentence`, the allowed types, and the subjects git writes itself."""
    K_TEST_SIZE = "small"

    def test_accepts_a_typed_scoped_subject(self) -> None:
        self.assertEqual(subject_problems("fix(core): mend the reader\n\nBacklog: B-1\n"), [])

    def test_accepts_a_breaking_mark_and_two_scopes(self) -> None:
        self.assertEqual(subject_problems("refactor(ui,help)!: rename the pane\n"), [])

    def test_refuses_a_subject_without_type(self) -> None:
        self.assertEqual(subject_problems("mended it\n"), ["the subject 'mended it' is not 'type(scope): sentence'"])

    def test_refuses_a_subject_without_scope(self) -> None:
        self.assertEqual(len(subject_problems("fix: mend it\n")), 1)

    def test_refuses_a_type_the_skill_does_not_list(self) -> None:
        self.assertEqual(subject_problems("ci(core): run it\n"), ["the type 'ci' is not one of " + "feat, fix, refactor, perf, test, docs, build, chore"])

    def test_refuses_a_capital_and_a_period(self) -> None:
        self.assertEqual(len(subject_problems("fix(core): Mend it.\n")), 2)

    def test_refuses_a_subject_of_72_characters(self) -> None:
        self.assertEqual(len(subject_problems("fix(core): " + "a" * 61 + "\n")), 1)

    def test_accepts_a_subject_of_71_characters(self) -> None:
        self.assertEqual(subject_problems("fix(core): " + "a" * 60 + "\n"), [])

    def test_leaves_the_subjects_git_writes_itself_alone(self) -> None:
        for subject in ("fixup! fix(core): a", "squash! anything", "amend! Anything.", "Revert \"fix(core): a\""):
            self.assertEqual(subject_problems(subject + "\n"), [], subject)


if __name__ == "__main__":
    unittest.main()
