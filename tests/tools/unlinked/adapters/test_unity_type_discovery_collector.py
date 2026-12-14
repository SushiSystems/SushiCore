# test_unity_type_discovery_collector.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the Unity type discovery collector."""

from __future__ import annotations

import unittest
from pathlib import Path

from sushicore.tools.unlinked.adapters.unity_type_discovery_collector import UnityTypeDiscoveryCollector
from sushicore.tools.unlinked.model import FileEntry

K_SCRIPT_GUID = "a" * 32
K_ASSET = "%YAML 1.1\n--- !u!114 &1\nMonoBehaviour:\n  m_Script: {fileID: 11500000, guid: " + K_SCRIPT_GUID + ", type: 3}\n"


def _entry(rel_path: str) -> FileEntry:
    """Returns a text entry for rel_path."""
    return FileEntry(0, rel_path, Path("/r") / rel_path, False)


class UnityTypeDiscoveryCollectorTest(unittest.TestCase):
    """Tests the Unity type discovery collector."""

    K_TEST_SIZE = "small"

    def test_facts_keep_an_asset_whose_type_a_filter_names(self) -> None:
        collector = UnityTypeDiscoveryCollector()
        collector.observe(_entry("Assets/Editor/Workshop.cs"), 'AssetDatabase.FindAssets("t:VehicleRecipe")', True)
        collector.observe(_entry("Assets/Code/VehicleRecipe.cs.meta"), f"guid: {K_SCRIPT_GUID}\n", True)
        collector.observe(_entry("Assets/Data/T64.asset"), K_ASSET, True)
        self.assertEqual(collector.facts().kept_paths, frozenset({"Assets/Data/T64.asset"}))

    def test_facts_keep_no_asset_whose_type_no_filter_names(self) -> None:
        collector = UnityTypeDiscoveryCollector()
        collector.observe(_entry("Assets/Editor/Workshop.cs"), 'AssetDatabase.FindAssets("t:Prefab")', True)
        collector.observe(_entry("Assets/Code/VehicleRecipe.cs.meta"), f"guid: {K_SCRIPT_GUID}\n", True)
        collector.observe(_entry("Assets/Data/T64.asset"), K_ASSET, True)
        self.assertEqual(collector.facts().kept_paths, frozenset())


if __name__ == "__main__":
    unittest.main()
