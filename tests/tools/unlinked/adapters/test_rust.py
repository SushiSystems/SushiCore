# test_rust.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests RustAdapter crate roots and mod.rs directory aliasing."""

from __future__ import annotations

import unittest
from pathlib import Path

from sushicore.tools.unlinked.adapters.rust import RustAdapter
from sushicore.tools.unlinked.model import FileEntry


class RustAdapterTest(unittest.TestCase):
    """Covers Rust crate roots and mod.rs parent-directory aliases."""

    K_TEST_SIZE = "small"

    def test_crate_entry_points_are_roots(self) -> None:
        adapter = RustAdapter()
        for rel in ("src/lib.rs", "src/main.rs", "build.rs", "src/bin/cli.rs"):
            entry = FileEntry(0, rel, Path("/r") / rel, False)
            self.assertTrue(adapter.is_root(entry, frozenset({rel})))

    def test_mod_rs_aliases_parent_directory(self) -> None:
        adapter = RustAdapter()
        entry = FileEntry(0, "src/audio/mod.rs", Path("/r/src/audio/mod.rs"), False)
        self.assertEqual(adapter.aliases_of(entry, ""), (("src/audio/mod.rs", "audio"),))


if __name__ == "__main__":
    unittest.main()
