# test_backlog_ids.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests tools/commits/backlog_ids.py: the rows of a table in memory, the backlog of a repository once."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sushicore.tools.commits.backlog_ids import ids_in, open_ids
from tests.tools.repo_builder import Repo

K_TABLE = "| ID | Pri |\n| --- | --- |\n| B-1 | P1 |\n| RW-22 | P2 |\n| TASK-3 | P2 |\n"
K_KNOWN = frozenset({"B-1", "RW-22"})


class IdsInTest(unittest.TestCase):
    """Reads the IDs of one backlog file held in memory."""
    K_TEST_SIZE = "small"

    def test_ids_in_reads_the_backlog_ids_that_open_the_rows(self) -> None:
        self.assertEqual(ids_in(K_TABLE), K_KNOWN)


class OpenIdsTest(unittest.TestCase):
    """Reads the IDs of the backlog of a git repository that has no tools/settings.py."""
    K_TEST_SIZE = "medium"

    def setUp(self) -> None:
        self.repo = Repo()
        self.addCleanup(self.repo.close)
        self.repo.write("docs/backlog/GENERAL.md", K_TABLE)
        self.repo.commit("chore: start")

    def test_open_ids_reads_the_backlog_on_disk_and_at_a_revision(self) -> None:
        self.assertEqual((open_ids(self.repo.root, None), open_ids(self.repo.root, "HEAD")), (K_KNOWN, K_KNOWN))

    def test_open_ids_of_a_folder_without_a_backlog_is_empty(self) -> None:
        with tempfile.TemporaryDirectory() as empty:
            self.assertEqual(open_ids(Path(empty), None), frozenset())


if __name__ == "__main__":
    unittest.main()
