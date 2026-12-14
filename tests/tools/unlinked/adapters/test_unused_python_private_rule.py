# test_unused_python_private_rule.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the unused Python private rule."""

from __future__ import annotations

import unittest
from pathlib import Path

from sushicore.tools.unlinked.adapters import default_adapters
from sushicore.tools.unlinked.adapters.python_private_collector import PythonPrivateCollector
from sushicore.tools.unlinked.adapters.unused_python_private_rule import UnusedPythonPrivateRule
from sushicore.tools.unlinked.scanner import build_index

from ..memory_source import MemorySource


class UnusedPythonPrivateRuleTest(unittest.TestCase):
    """Tests the unused Python private rule."""

    K_TEST_SIZE = "small"

    def test_findings_name_a_dead_helper_and_skip_one_another_module_imports(self) -> None:
        source = MemorySource({
            "pkg/__init__.py": "from pkg.mod import _shared\n",
            "pkg/mod.py": (
                "def _dead_helper() -> int:\n    return 1\n\n"
                "def _shared() -> int:\n    return 2\n\n"
                "def _used_locally() -> int:\n    return 3\n\n"
                "def public() -> int:\n    return _used_locally()\n"
            ),
        })
        index = build_index(Path("/repo"), source, default_adapters(), (PythonPrivateCollector(),))
        found = [finding.message for finding in UnusedPythonPrivateRule().findings(index)]
        self.assertEqual(found, ["unused private symbol: _dead_helper is never referenced"])

    def test_findings_skip_a_private_name_a_contract_protocol_reads(self) -> None:
        source = MemorySource({"cli/config.py": "_ENV_OVERRIDES = {}\n"})
        collector = PythonPrivateCollector(frozenset({"_ENV_OVERRIDES"}))
        index = build_index(Path("/repo"), source, default_adapters(), (collector,))
        self.assertEqual(list(UnusedPythonPrivateRule().findings(index)), [])


if __name__ == "__main__":
    unittest.main()
