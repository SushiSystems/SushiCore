# test_unwired_cpp_header_report.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the unwired C++ header report."""

from __future__ import annotations

import unittest
from pathlib import Path

from sushicore.tools.unlinked.adapters import default_adapters
from sushicore.tools.unlinked.adapters.cpp_include_collector import IncludeCollector
from sushicore.tools.unlinked.adapters.unwired_cpp_header_report import UnwiredCppHeaderReport
from sushicore.tools.unlinked.scanner import build_index

from ..memory_source import MemorySource


class UnwiredCppHeaderReportTest(unittest.TestCase):
    """Tests the unwired C++ header report."""

    K_TEST_SIZE = "small"

    def test_findings_name_a_test_only_header_and_skip_a_test_double(self) -> None:
        source = MemorySource({
            "modules/core/a/include/A/unwired.hpp": "#pragma once\n",
            "modules/core/a/include/A/memory_fake.hpp": "#pragma once\n",
            "tests/core/test_a.cpp": '#include "A/unwired.hpp"\n#include "A/memory_fake.hpp"\n',
        })
        index = build_index(Path("/repo"), source, default_adapters(), (IncludeCollector(),), is_closed_repo=True)
        found = [finding.path.as_posix() for finding in UnwiredCppHeaderReport().findings(index)]
        self.assertEqual(found, ["/repo/modules/core/a/include/A/unwired.hpp"])


if __name__ == "__main__":
    unittest.main()
