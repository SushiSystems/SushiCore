# test_unity_scene_collector.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the Unity scene collector."""

from __future__ import annotations

import unittest
from pathlib import Path

from sushicore.tools.unlinked.adapters.unity_scene_collector import UnitySceneCollector
from sushicore.tools.unlinked.model import FileEntry


class UnitySceneCollectorTest(unittest.TestCase):
    """Tests the Unity scene collector."""

    K_TEST_SIZE = "small"

    def test_facts_keep_assets_after_a_binary_scene(self) -> None:
        collector = UnitySceneCollector()
        collector.observe(FileEntry(0, "Assets/Main.unity", Path("/r/a"), True), None, True)
        self.assertEqual(collector.facts().opaque_dirs, frozenset({"Assets"}))

    def test_facts_keep_nothing_after_a_text_scene(self) -> None:
        collector = UnitySceneCollector()
        collector.observe(FileEntry(0, "Assets/Main.unity", Path("/r/a"), False), "%YAML 1.1\n", True)
        self.assertEqual(collector.facts().opaque_dirs, frozenset())


if __name__ == "__main__":
    unittest.main()
