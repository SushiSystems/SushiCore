# test_matching.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests glob, opaque-folder and token-index matching."""

from __future__ import annotations

import unittest
from pathlib import Path

from sushicore.tools.unlinked.matching import (
    is_glob_matched,
    is_in_opaque_dir,
    is_referenced_externally,
)
from sushicore.tools.unlinked.model import GlobRule


class MatchingTest(unittest.TestCase):
    """Tests glob, opaque-folder and token-index matching."""

    K_TEST_SIZE = "small"

    def test_is_glob_matched_reads_a_double_star_as_zero_or_more_folders(self) -> None:
        globs = (GlobRule("source", "**/*.cpp"),)
        self.assertTrue(is_glob_matched("source/a.cpp", globs))
        self.assertTrue(is_glob_matched("source/x/a.cpp", globs))
        self.assertFalse(is_glob_matched("other/a.cpp", globs))

    def test_is_in_opaque_dir_keeps_files_below_the_folder_only(self) -> None:
        self.assertTrue(is_in_opaque_dir("Assets/a.png", frozenset({"Assets"})))
        self.assertFalse(is_in_opaque_dir("AssetsX/a.png", frozenset({"Assets"})))

    def test_is_referenced_externally_ignores_a_token_seen_only_in_the_file_itself(self) -> None:
        self.assertFalse(is_referenced_externally(frozenset({3}), ("name",), {"name": 3}))
        self.assertTrue(is_referenced_externally(frozenset({3}), ("name",), {"name": -1}))


if __name__ == "__main__":
    unittest.main()
