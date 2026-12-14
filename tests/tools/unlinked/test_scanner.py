# test_scanner.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests single-pass token extraction and 2-state RepoIndex construction."""

from __future__ import annotations

import unittest
from pathlib import Path

from sushicore.tools.unlinked.adapters import default_adapters
from sushicore.tools.unlinked.model import FileEntry, StackFacts
from sushicore.tools.unlinked.model import K_MULTI_FILE
from sushicore.tools.unlinked.scanner import build_index, extract_tokens

from .memory_source import MemorySource


class _OpaqueCollector:
    """Marks the folder of every file it sees opaque, as a stand-in collector."""

    def __init__(self) -> None:
        """Starts having seen nothing."""
        self._seen: list[str] = []

    @property
    def key(self) -> str:
        """Names the facts."""
        return "opaque"

    def observe(self, entry: FileEntry, text: str | None, is_whole: bool) -> None:
        """Records the file."""
        self._seen.append(entry.rel_path)

    def facts(self) -> StackFacts:
        """Returns the folders of the files seen."""
        return StackFacts(opaque_dirs=frozenset(path.rsplit("/", 1)[0] for path in self._seen),
                          data="seen " + ", ".join(self._seen))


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
        source = MemorySource({
            "a.py": "unique_a shared_tok\n",
            "b.py": "unique_b shared_tok\n",
        })
        index = build_index(Path("/repo"), source, default_adapters())
        self.assertEqual(index.seen_in["unique_a"], 0)
        self.assertEqual(index.seen_in["unique_b"], 1)
        self.assertEqual(index.seen_in["shared_tok"], K_MULTI_FILE)

    def test_known_findings_file_and_vendored_files_count_as_no_reference(self) -> None:
        source = MemorySource({
            "tools/known_findings.toml": 'paths = ["dead_file.txt"]\n',
            "Assets/ThirdParty/lib.txt": "vendored_token\n",
            "a.py": "x = 1\n",
        })
        index = build_index(Path("/repo"), source, default_adapters())
        self.assertNotIn("dead_file.txt", index.seen_in)
        self.assertNotIn("vendored_token", index.seen_in)

    def test_collector_facts_and_opaque_folders_reach_the_index(self) -> None:
        source = MemorySource({"gen/a.txt": "x\n"})
        index = build_index(Path("/repo"), source, default_adapters(), (_OpaqueCollector(),))
        self.assertIn("gen", index.opaque_dirs)
        self.assertEqual(index.facts_of("opaque"), "seen gen/a.txt")


if __name__ == "__main__":
    unittest.main()
