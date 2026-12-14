# test_unlinked_cpp_header_rule.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the unlinked C++ header rule."""

from __future__ import annotations

import unittest
from pathlib import Path

from sushicore.tools.unlinked.adapters import default_adapters
from sushicore.tools.unlinked.adapters.cpp_include_collector import IncludeCollector
from sushicore.tools.unlinked.adapters.unlinked_cpp_header_rule import UnlinkedCppHeaderRule
from sushicore.tools.unlinked.scanner import build_index

from ..memory_source import MemorySource


class UnlinkedCppHeaderRuleTest(unittest.TestCase):
    """Tests the unlinked C++ header rule."""

    K_TEST_SIZE = "small"

    def test_findings_name_a_header_only_its_own_source_includes(self) -> None:
        source = MemorySource({
            "applications/app/source/dead_panel.hpp": "#pragma once\n",
            "applications/app/source/dead_panel.cpp": '#include "dead_panel.hpp"\n',
            "applications/app/source/used.hpp": "#pragma once\n",
            "applications/app/source/main.cpp": '#include "used.hpp"\n',
            "docs/agent/2026_01_01_OLD/REPORT.md": "Touched dead_panel.hpp\n",
        })
        index = build_index(Path("/repo"), source, default_adapters(), (IncludeCollector(),))
        found = [finding.path.as_posix() for finding in UnlinkedCppHeaderRule().findings(index)]
        self.assertEqual(found, ["/repo/applications/app/source/dead_panel.hpp"])


if __name__ == "__main__":
    unittest.main()
