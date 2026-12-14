# test_cpp_include_collector.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the C++ include collector and its include graph."""

from __future__ import annotations

import unittest
from pathlib import Path

from sushicore.tools.unlinked.adapters.cpp_include_collector import IncludeCollector, IncludeGraph
from sushicore.tools.unlinked.model import FileEntry


class IncludeCollectorTest(unittest.TestCase):
    """Tests the C++ include collector and its include graph."""

    K_TEST_SIZE = "small"

    def test_observe_files_production_and_test_includes_apart(self) -> None:
        collector = IncludeCollector()
        collector.observe(FileEntry(0, "source/a.cpp", Path("/r/source/a.cpp"), False), '#include "x/b.hpp"\n', True)
        collector.observe(FileEntry(1, "tests/t.cpp", Path("/r/tests/t.cpp"), False), "#include <c.hpp>\n", True)
        graph = collector.facts().data
        self.assertEqual(graph, IncludeGraph({"b.hpp": frozenset({"source/a.cpp"})}, {"c.hpp": frozenset({"tests/t.cpp"})}))

    def test_observe_counts_an_umbrella_header_as_no_includer(self) -> None:
        collector = IncludeCollector()
        collector.observe(FileEntry(0, "source/umbrella.hpp", Path("/r/u"), False), '#include "b.hpp"\n', True)
        self.assertEqual(collector.facts().data, IncludeGraph({}, {}))


if __name__ == "__main__":
    unittest.main()
