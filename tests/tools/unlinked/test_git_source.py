# test_git_source.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests GitFileSource file listing, binary detection and chunked streaming."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sushicore.tools.unlinked.git_source import GitFileSource, K_SMALL_TEXT_BYTES


class GitFileSourceTest(unittest.TestCase):
    """Covers GitFileSource on a temporary directory outside git."""

    K_TEST_SIZE = "medium"

    def setUp(self) -> None:
        """Creates a temporary folder cleaned up after each test."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_lists_text_and_detects_binary_by_extension_and_nul(self) -> None:
        (self.root / "a.py").write_text("x = 1\n", encoding="utf-8")
        (self.root / "img.png").write_bytes(b"not really png")
        (self.root / "raw.custom").write_bytes(b"abc\x00def")
        source = GitFileSource(self.root)
        self.assertEqual(source.list_paths(), ("a.py", "img.png", "raw.custom"))
        self.assertFalse(source.is_binary("a.py"))
        self.assertTrue(source.is_binary("img.png"))
        self.assertTrue(source.is_binary("raw.custom"))

    def test_read_small_text_returns_none_above_cap_and_chunks_stream_all(self) -> None:
        payload = "token_start " + ("a" * K_SMALL_TEXT_BYTES) + " token_end"
        (self.root / "big.txt").write_text(payload, encoding="utf-8")
        source = GitFileSource(self.root)
        self.assertIsNone(source.read_small_text("big.txt"))
        joined = "".join(source.iter_chunks("big.txt"))
        self.assertIn("token_start", joined)
        self.assertIn("token_end", joined)


if __name__ == "__main__":
    unittest.main()
