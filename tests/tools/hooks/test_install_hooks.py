# test_install_hooks.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the hook installer: what it asks git and reports on values in memory, and git on a real repository."""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path


from sushicore.tools.hooks import install_hooks  # noqa: E402
from sushicore.tools.hooks.install_hooks import (  # noqa: E402
    Outcome,
    hooks_path_command,
    is_retired_hook,
    outcome_of,
    retired_hook_places,
    root_of,
)
from tests.tools.repo_builder import Repo  # noqa: E402

K_ROOT = Path("some") / "repo"


class InstallDecisionTest(unittest.TestCase):
    """Covers the command, the root and the report, which need no git."""

    K_TEST_SIZE = "small"

    def test_the_command_sets_the_hooks_path_of_the_given_repository(self) -> None:
        self.assertEqual(hooks_path_command(K_ROOT),
                         ["git", "-C", str(K_ROOT), "config", "core.hooksPath", "tools/hooks"])

    def test_the_root_is_the_first_argument_or_the_current_folder(self) -> None:
        current = Path("here")
        self.assertEqual(root_of(["other", "ignored"], current), Path("other"))
        self.assertEqual(root_of([], current), current)

    def test_an_accepted_path_reports_on_stdout_and_exits_clean(self) -> None:
        self.assertEqual(outcome_of(K_ROOT, True),
                         Outcome(0, "git now runs the commit-msg hook in tools/hooks", ""))

    def test_each_removed_hook_is_reported_on_its_own_line(self) -> None:
        removed = [Path("r") / "tools" / "hooks" / "pre-commit"]
        self.assertEqual(outcome_of(K_ROOT, True, removed).out,
                         "git now runs the commit-msg hook in tools/hooks\n"
                         "removed the old pre-commit hook r/tools/hooks/pre-commit")

    def test_the_old_hook_is_looked_for_in_the_tracked_folder_and_in_git_s_own(self) -> None:
        git_dir = Path("r") / ".git"
        self.assertEqual(retired_hook_places(K_ROOT, git_dir),
                         [K_ROOT / "tools" / "hooks" / "pre-commit", git_dir / "hooks" / "pre-commit"])
        self.assertEqual(retired_hook_places(K_ROOT, None), [K_ROOT / "tools" / "hooks" / "pre-commit"])

    def test_only_a_hook_that_runs_the_removed_check_is_retired(self) -> None:
        self.assertTrue(is_retired_hook("exec python -m sushicore.tools.hooks.pre_commit \"$root\"\n"))
        self.assertFalse(is_retired_hook("exec ./my-own-check\n"))

    def test_a_refused_path_reports_on_stderr_and_fails(self) -> None:
        self.assertEqual(outcome_of(K_ROOT, False),
                         Outcome(1, "", f"cannot set core.hooksPath in {K_ROOT}; is it a git repository?"))


class InstallTest(unittest.TestCase):
    """Runs the installer against git on a real repository and on a folder that is none."""

    K_TEST_SIZE = "medium"

    def test_install_sets_the_hooks_path_of_a_repository(self) -> None:
        repo = Repo()
        self.addCleanup(repo.close)
        self.assertTrue(install_hooks.install(repo.root))
        self.assertEqual(repo.git("config", "core.hooksPath").strip(), "tools/hooks")

    def test_main_reports_the_hooks_path_it_set(self) -> None:
        repo = Repo()
        self.addCleanup(repo.close)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(install_hooks.main([str(repo.root)]), 0)
        self.assertEqual(out.getvalue(), "git now runs the commit-msg hook in tools/hooks\n")

    def test_main_removes_the_old_pre_commit_hook_from_both_places(self) -> None:
        repo = Repo()
        self.addCleanup(repo.close)
        old = "exec python -m sushicore.tools.hooks.pre_commit \"$root\"\n"
        repo.write("tools/hooks/pre-commit", old)
        repo.write(".git/hooks/pre-commit", old)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(install_hooks.main([str(repo.root)]), 0)
        self.assertEqual(((repo.root / "tools/hooks/pre-commit").exists(),
                          (repo.root / ".git/hooks/pre-commit").exists()), (False, False))

    def test_main_keeps_a_pre_commit_hook_it_did_not_install(self) -> None:
        repo = Repo()
        self.addCleanup(repo.close)
        repo.write("tools/hooks/pre-commit", "exec ./my-own-check\n")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(install_hooks.main([str(repo.root)]), 0)
        self.assertTrue((repo.root / "tools/hooks/pre-commit").exists())

    def test_reports_a_folder_that_is_no_repository(self) -> None:
        errors = io.StringIO()
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stderr(errors):
            self.assertEqual(install_hooks.main([folder]), 1)
        self.assertIn("is it a git repository?", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
