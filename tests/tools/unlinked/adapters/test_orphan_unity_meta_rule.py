# test_orphan_unity_meta_rule.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the orphan Unity meta rule."""

from __future__ import annotations

import unittest
from pathlib import Path

from sushicore.tools.unlinked.adapters import default_adapters
from sushicore.tools.unlinked.adapters.orphan_unity_meta_rule import OrphanUnityMetaRule
from sushicore.tools.unlinked.scanner import build_index

from ..memory_source import MemorySource


class OrphanUnityMetaRuleTest(unittest.TestCase):
    """Tests the orphan Unity meta rule."""

    K_TEST_SIZE = "small"

    def test_findings_name_a_meta_whose_target_is_neither_tracked_nor_on_disk(self) -> None:
        source = MemorySource({
            "Assets/Scripts/Player.cs": "class Player {}\n",
            "Assets/Scripts/Player.cs.meta": "guid: " + ("a" * 32) + "\n",
            "Assets/Scripts.meta": "guid: " + ("b" * 32) + "\n",
            "Assets/Scripts/Missing.cs.meta": "guid: " + ("c" * 32) + "\n",
        })
        index = build_index(Path("/repo"), source, default_adapters())
        rule = OrphanUnityMetaRule(exists=lambda path: False)
        self.assertEqual([f.path.as_posix() for f in rule.findings(index)], ["/repo/Assets/Scripts/Missing.cs.meta"])

    def test_findings_skip_a_meta_whose_ignored_target_is_on_disk(self) -> None:
        source = MemorySource({"Assets/Pack.unitypackage.meta": "guid: " + ("d" * 32) + "\n"})
        index = build_index(Path("/repo"), source, default_adapters())
        rule = OrphanUnityMetaRule(exists=lambda path: True)
        self.assertEqual(list(rule.findings(index)), [])


if __name__ == "__main__":
    unittest.main()
