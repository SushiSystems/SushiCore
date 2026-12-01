# test_staged_tree.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that the index is written to a temporary folder and that the folder is removed again."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sushicore.tools.hooks.staged_tree import StagedTree, differing_files
from tests.tools.repo_builder import Repo, without_commit_dates


class StagedTreeTest(unittest.TestCase):
    """Builds a repository with one staged file and an unstaged edit of it."""

    K_TEST_SIZE = "medium"

    def setUp(self) -> None:
        self.repo = Repo()
        self.addCleanup(self.repo.close)
        self.repo.write("src/a.py", "x = 1\n")
        self.repo.commit("first")
        self.repo.write("src/a.py", "x = 2\n")
        self.repo.git("add", "src/a.py")
        self.repo.write("src/a.py", "x = 3\n")
        self.environ = without_commit_dates()

    def test_the_file_whose_disk_copy_differs_is_named(self) -> None:
        self.assertEqual(differing_files(self.repo.root, self.environ), ["src/a.py"])

    def test_the_folder_holds_the_staged_text(self) -> None:
        with StagedTree(self.repo.root, self.environ) as tree:
            problem = tree.write()
            text = (tree.path / "src" / "a.py").read_text(encoding="utf-8")
        self.assertEqual((problem, text), (None, "x = 2\n"))

    def test_the_folder_is_in_the_temporary_directory_and_removed_on_exit(self) -> None:
        with StagedTree(self.repo.root, self.environ) as tree:
            tree.write()
            folder = tree.path
        self.assertEqual((folder.parent.resolve(), folder.exists()), (Path(tempfile.gettempdir()).resolve(), False))

    def test_the_working_tree_keeps_its_unstaged_edit(self) -> None:
        with StagedTree(self.repo.root, self.environ) as tree:
            tree.write()
        self.assertEqual((self.repo.root / "src" / "a.py").read_text(encoding="utf-8"), "x = 3\n")


if __name__ == "__main__":
    unittest.main()
