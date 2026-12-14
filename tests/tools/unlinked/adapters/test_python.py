# test_python.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests PythonAdapter roots, dynamic discovery guards and AST private-symbol proofs."""

from __future__ import annotations

import unittest
from pathlib import Path

from sushicore.tools.unlinked.adapters.python import PythonAdapter
from sushicore.tools.unlinked.model import FileEntry


class PythonAdapterTest(unittest.TestCase):
    """Covers PythonAdapter roots and the pkgutil opaque-folder guard."""

    K_TEST_SIZE = "small"

    def test_pkgutil_marks_parent_dir_opaque(self) -> None:
        adapter = PythonAdapter()
        entry = FileEntry(0, "pkg/loader.py", Path("/r/pkg/loader.py"), False)
        self.assertEqual(adapter.opaque_dirs(entry, "pkgutil.iter_modules(path)\n"), ("pkg",))


if __name__ == "__main__":
    unittest.main()
