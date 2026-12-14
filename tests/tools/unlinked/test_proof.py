# test_proof.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the stack-free proofs: an unlinked file and an unlinked docs page."""

from __future__ import annotations

import unittest
from pathlib import Path

from sushicore.tools.unlinked.adapters import default_adapters
from sushicore.tools.unlinked.model import FileEntry, RepoIndex
from sushicore.tools.unlinked.proof import unlinked_docs, unlinked_files
from sushicore.tools.unlinked.scanner import build_index

from .memory_source import MemorySource


class ProofTest(unittest.TestCase):
    """Covers true positives and zero-false-positive guards of the generic proofs."""

    K_TEST_SIZE = "small"

    def test_unlinked_file_reports_orphan_and_skips_referenced_or_globbed(self) -> None:
        source = MemorySource({
            "CMakeLists.txt": 'file(GLOB SRC "source/gen_*.cpp")\nadd_library(x source/used.cpp)\n',
            "source/used.cpp": "int used() { return 1; }\n",
            "source/gen_one.cpp": "int gen() { return 2; }\n",
            "source/orphan_internal.hpp": "#pragma once\n",
        })
        index = build_index(Path("/repo"), source, default_adapters())
        found = [entry.rel_path for entry in unlinked_files(index)]
        self.assertEqual(found, ["source/orphan_internal.hpp"])

    def test_unlinked_doc_reports_orphan_doc_and_keeps_linked_and_archive(self) -> None:
        source = MemorySource({
            "docs/README.md": "See [guide](guides/used.md).\n",
            "docs/guides/used.md": "# Used\n",
            "docs/guides/orphan_page.md": "# Orphan\n",
            "docs/archive/old_note.md": "# Old\n",
        })
        index = build_index(Path("/repo"), source, default_adapters())
        found = [entry.rel_path for entry in unlinked_docs(index)]
        self.assertEqual(found, ["docs/guides/orphan_page.md"])

    def test_unlinked_file_follows_a_meta_guid_to_its_script(self) -> None:
        guid_used = "a" * 32
        source = MemorySource({
            "Assets/Main.unity": f"m_Script: {{fileID: 11500000, guid: {guid_used}, type: 3}}\n",
            "Assets/Scripts/Player.cs": "class Player {}\n",
            "Assets/Scripts/Player.cs.meta": f"fileFormatVersion: 2\nguid: {guid_used}\n",
            "Assets/Scripts/DeadScript.cs": "class DeadScript {}\n",
            "Assets/Scripts/DeadScript.cs.meta": "fileFormatVersion: 2\nguid: " + ("b" * 32) + "\n",
        })
        index = build_index(Path("/repo"), source, default_adapters())
        self.assertEqual([e.rel_path for e in unlinked_files(index)], ["Assets/Scripts/DeadScript.cs"])


    def test_unlinked_files_skip_a_path_a_stack_keeps(self) -> None:
        entry = FileEntry(0, "Assets/Grass.png", Path("/repo/Assets/Grass.png"), True)
        index = RepoIndex(Path("/repo"), (entry,), {}, frozenset(), {}, (), frozenset(),
                          kept_paths=frozenset({"Assets/Grass.png"}))
        self.assertEqual(list(unlinked_files(index)), [])

if __name__ == "__main__":
    unittest.main()
