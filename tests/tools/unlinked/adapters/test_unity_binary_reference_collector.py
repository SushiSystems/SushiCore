# test_unity_binary_reference_collector.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the Unity binary reference collector."""

from __future__ import annotations

import unittest
import struct
from pathlib import Path

from sushicore.tools.unlinked.adapters.unity_binary_reference_collector import UnityBinaryReferenceCollector
from sushicore.tools.unlinked.adapters.unity_serialized_header import guid_key
from sushicore.tools.unlinked.model import FileEntry

K_GUID = "0123456789abcdef0123456789abcdef"
K_TERRAIN = struct.pack(">IIII", 0, 0, 22, 0) + bytes(16) + struct.pack(">Q", 80) + bytes(8) + guid_key(K_GUID) + bytes(16)


class UnityBinaryReferenceCollectorTest(unittest.TestCase):
    """Tests the Unity binary reference collector."""

    K_TEST_SIZE = "small"

    def test_facts_keep_an_asset_a_binary_terrain_names_by_guid(self) -> None:
        collector = UnityBinaryReferenceCollector(read_head=lambda path, size: K_TERRAIN[:size])
        collector.observe(FileEntry(0, "Assets/Grass.png.meta", Path("/r/m"), False), f"guid: {K_GUID}\n", True)
        collector.observe(FileEntry(1, "Assets/Terrain.asset", Path("/r/t"), True), None, True)
        self.assertEqual(collector.facts().kept_paths, frozenset({"Assets/Grass.png"}))

    def test_facts_keep_assets_opaque_after_an_unreadable_binary_header(self) -> None:
        collector = UnityBinaryReferenceCollector(read_head=lambda path, size: b"\x00" * 8)
        collector.observe(FileEntry(1, "Assets/Main.unity", Path("/r/s"), True), None, True)
        self.assertEqual(collector.facts().opaque_dirs, frozenset({"Assets"}))

    def test_facts_ignore_a_binary_file_unity_does_not_serialize(self) -> None:
        collector = UnityBinaryReferenceCollector(read_head=lambda path, size: b"")
        collector.observe(FileEntry(1, "Assets/Grass.png", Path("/r/g"), True), None, True)
        self.assertEqual((collector.facts().kept_paths, collector.facts().opaque_dirs), (frozenset(), frozenset()))


if __name__ == "__main__":
    unittest.main()
