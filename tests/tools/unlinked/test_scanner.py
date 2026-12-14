# test_scanner.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests single-pass token extraction and 2-state RepoIndex construction."""

from __future__ import annotations

import unittest
from collections.abc import Iterator
from pathlib import Path

from sushicore.tools.unlinked.adapters import default_adapters
from sushicore.tools.unlinked.model import K_MULTI_FILE
from sushicore.tools.unlinked.scanner import build_index, extract_tokens


class _MemorySource:
    """In-memory FileSource for deterministic small unit tests."""

    def __init__(self, files: dict[str, str], binaries: frozenset[str] = frozenset()) -> None:
        """Stores virtual POSIX paths, text bodies and binary flags."""
        self._files = files
        self._binaries = binaries

    def list_paths(self) -> tuple[str, ...]:
        """Returns sorted virtual relative paths."""
        return tuple(sorted(self._files))

    def abs_path(self, rel_path: str) -> Path:
        """Returns a synthetic absolute path under /repo."""
        return Path("/repo") / rel_path

    def is_binary(self, rel_path: str) -> bool:
        """Reports whether rel_path is marked binary."""
        return rel_path in self._binaries

    def iter_chunks(self, rel_path: str) -> Iterator[str]:
        """Yields the full virtual text as one chunk."""
        yield self._files[rel_path]

    def read_small_text(self, rel_path: str) -> str | None:
        """Returns the virtual text body."""
        return self._files[rel_path]


class ScannerTest(unittest.TestCase):
    """Covers token extraction and 2-state seen_in transitions."""

    K_TEST_SIZE = "small"

    def test_extract_tokens_handles_identifiers_slugs_and_paths(self) -> None:
        tokens = extract_tokens('include "foo/bar-baz.hpp" and my_symbol from pkg.commands.diff_command')
        self.assertIn("foo/bar-baz.hpp", tokens)
        self.assertIn("bar-baz.hpp", tokens)
        self.assertIn("bar-baz", tokens)
        self.assertIn("my_symbol", tokens)
        self.assertIn("pkg.commands.diff_command", tokens)
        self.assertIn("diff_command", tokens)

    def test_seen_in_marks_single_file_id_and_multi_file_sentinel(self) -> None:
        source = _MemorySource({
            "a.py": "unique_a shared_tok\n",
            "b.py": "unique_b shared_tok\n",
        })
        index = build_index(Path("/repo"), source, default_adapters())
        self.assertEqual(index.seen_in["unique_a"], 0)
        self.assertEqual(index.seen_in["unique_b"], 1)
        self.assertEqual(index.seen_in["shared_tok"], K_MULTI_FILE)

    def test_known_findings_file_and_vendored_files_count_as_no_reference(self) -> None:
        source = _MemorySource({
            "tools/known_findings.toml": 'paths = ["dead_file.txt"]\n',
            "Assets/ThirdParty/lib.txt": "vendored_token\n",
            "a.py": "x = 1\n",
        })
        index = build_index(Path("/repo"), source, default_adapters())
        self.assertNotIn("dead_file.txt", index.seen_in)
        self.assertNotIn("vendored_token", index.seen_in)

    def test_binary_unity_scene_sets_guard_flag(self) -> None:
        source = _MemorySource(
            {"Assets/Main.unity": ""},
            binaries=frozenset({"Assets/Main.unity"}),
        )
        index = build_index(Path("/repo"), source, default_adapters())
        self.assertTrue(index.unity_binary_scenes)


if __name__ == "__main__":
    unittest.main()
