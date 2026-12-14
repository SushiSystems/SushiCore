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
    """Covers Unity roots and GUID extraction from .meta files."""

    K_TEST_SIZE = "small"

    def test_magic_folders_and_asmdef_are_roots(self) -> None:
        adapter = UnityCsAdapter()
        for rel in ("Assets/Resources/Config.asset", "Assets/Scripts/Game.asmdef", "ProjectSettings/TagManager.asset"):
            entry = FileEntry(0, rel, Path("/r") / rel, False)
            self.assertTrue(adapter.is_root(entry, frozenset({rel})))

    def test_meta_guid_maps_to_target_path(self) -> None:
        adapter = UnityCsAdapter()
        guid = "0123456789abcdef0123456789abcdef"
        meta = FileEntry(0, "Assets/Scripts/Hero.cs.meta", Path("/r/m"), False)
        self.assertEqual(
            adapter.aliases_of(meta, f"fileFormatVersion: 2\nguid: {guid}\n"),
            (("Assets/Scripts/Hero.cs", guid),),
        )


if __name__ == "__main__":
    unittest.main()
