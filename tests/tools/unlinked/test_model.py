# test_model.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the immutable value types of sushicore.tools.unlinked.model."""

from __future__ import annotations

import unittest
from dataclasses import FrozenInstanceError
from pathlib import Path

from sushicore.tools.unlinked.model import (
    K_MULTI_FILE,
    FileEntry,
    GlobRule,
    PythonPrivateDef,
    RepoIndex,
)


class ModelTest(unittest.TestCase):
    """Covers immutability and defaults of unlinked checker value types."""

    K_TEST_SIZE = "small"

    def test_file_entry_is_frozen(self) -> None:
        entry = FileEntry(0, "a.py", Path("/repo/a.py"), False)
        with self.assertRaises(FrozenInstanceError):
            entry.rel_path = "b.py"  # type: ignore[misc]

    def test_repo_index_defaults_unity_binary_scenes_false(self) -> None:
        index = RepoIndex(
            root=Path("/repo"),
            files=(),
            seen_in={},
            roots=frozenset(),
            aliases={},
            globs=(GlobRule("", "*.py"),),
            opaque_dirs=frozenset(),
            python_privates=(PythonPrivateDef(0, Path("/repo/a.py"), 1, "_dead"),),
        )
        self.assertFalse(index.unity_binary_scenes)
        self.assertEqual(K_MULTI_FILE, -1)


if __name__ == "__main__":
    unittest.main()
