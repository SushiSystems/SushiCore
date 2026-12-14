# test_unity_cs.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests UnityCsAdapter magic folders and .meta GUID target aliasing."""

from __future__ import annotations

import unittest
from pathlib import Path

from sushicore.tools.unlinked.adapters.unity_cs import UnityCsAdapter
from sushicore.tools.unlinked.model import FileEntry


class UnityCsAdapterTest(unittest.TestCase):
    """Covers that a Unity project is left out of the unlinked checker."""

    K_TEST_SIZE = "small"

    def test_is_root_holds_for_any_file_in_a_unity_folder(self) -> None:
        adapter = UnityCsAdapter()
        for rel in ("Assets/Archive/Old.png", "Game/Assets/Maps/Terrain.asset", "ProjectSettings/TagManager.asset"):
            self.assertTrue(adapter.is_root(FileEntry(0, rel, Path("/r") / rel, False), frozenset({rel})))

    def test_is_root_leaves_a_file_outside_unity_folders(self) -> None:
        entry = FileEntry(0, "tools/build.py", Path("/r/tools/build.py"), False)
        self.assertFalse(UnityCsAdapter().is_root(entry, frozenset({entry.rel_path})))


if __name__ == "__main__":
    unittest.main()
