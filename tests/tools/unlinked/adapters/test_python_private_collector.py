# test_python_private_collector.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the Python private collector."""

from __future__ import annotations

import unittest
from pathlib import Path

import ast

from sushicore.tools.unlinked.adapters.python_private_collector import (
    PythonPrivateCollector,
    protocol_private_names,
)
from sushicore.tools.unlinked.model import FileEntry


class PythonPrivateCollectorTest(unittest.TestCase):
    """Tests the Python private collector."""

    K_TEST_SIZE = "small"

    def test_observe_skips_a_decorated_private_and_a_module_using_globals(self) -> None:
        collector = PythonPrivateCollector()
        entry = FileEntry(0, "pkg/mod.py", Path("/r/pkg/mod.py"), False)
        collector.observe(entry, "@register\ndef _hook() -> None:\n    pass\n", True)
        collector.observe(entry, "def _dyn() -> None:\n    pass\nX = globals()\n", True)
        self.assertEqual(collector.facts().data.definitions, ())

    def test_observe_records_an_unused_private_of_a_whole_file_only(self) -> None:
        collector = PythonPrivateCollector()
        entry = FileEntry(4, "pkg/mod.py", Path("/r/pkg/mod.py"), False)
        collector.observe(entry, "_DEAD = 1\n", False)
        collector.observe(entry, "_DEAD = 1\n", True)
        self.assertEqual([item.name for item in collector.facts().data.definitions], ["_DEAD"])

    def test_protocol_private_names_reads_the_private_attributes_a_protocol_declares(self) -> None:
        tree = ast.parse("class Config(Protocol):\n    _ENV_OVERRIDES: dict\n    name: str\n")
        self.assertEqual(protocol_private_names(tree), frozenset({"_ENV_OVERRIDES"}))


if __name__ == "__main__":
    unittest.main()
