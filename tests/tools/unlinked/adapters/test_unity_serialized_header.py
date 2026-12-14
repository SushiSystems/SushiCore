# test_unity_serialized_header.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the reading of a binary Unity serialized-file header."""

from __future__ import annotations

import unittest
import struct

from sushicore.tools.unlinked.adapters.unity_serialized_header import (
    data_offset,
    guid_key,
    referenced_keys,
)


class UnitySerializedHeaderTest(unittest.TestCase):
    """Tests the reading of a binary Unity serialized-file header."""

    K_TEST_SIZE = "small"

    def test_data_offset_reads_the_64_bit_offset_of_version_22(self) -> None:
        header = struct.pack(">IIII", 0, 0, 22, 0) + bytes(16) + struct.pack(">Q", 9648) + bytes(8)
        self.assertEqual(data_offset(header), 9648)

    def test_data_offset_reads_the_32_bit_offset_of_version_17(self) -> None:
        header = struct.pack(">IIII", 0, 0, 17, 4096) + bytes(32)
        self.assertEqual(data_offset(header), 4096)

    def test_data_offset_refuses_a_text_file(self) -> None:
        self.assertIsNone(data_offset(b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!29 &1\n"))

    def test_guid_key_swaps_the_two_hex_digits_of_each_byte(self) -> None:
        self.assertEqual(guid_key("0123456789abcdef0123456789abcdef")[:4], bytes([0x10, 0x32, 0x54, 0x76]))

    def test_referenced_keys_finds_a_key_at_an_odd_offset(self) -> None:
        key = bytes(range(16))
        self.assertEqual(referenced_keys(b"xyz" + key + b"!", frozenset({key, bytes(16)})), frozenset({key}))


if __name__ == "__main__":
    unittest.main()
