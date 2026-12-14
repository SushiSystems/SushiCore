# test_proof.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests conservative proof predicates for files, docs, Unity metas and Python privates."""

from __future__ import annotations

import unittest
from collections.abc import Iterator
from pathlib import Path

from sushicore.tools.unlinked.adapters import default_adapters
from sushicore.tools.unlinked.proof import (
    orphan_unity_metas,
    unlinked_cpp_headers,
    unlinked_docs,
    unlinked_files,
    unwired_cpp_headers,
    unused_python_privates,
)
from sushicore.tools.unlinked.scanner import build_index


class _MemorySource:
    """In-memory FileSource for proof unit tests."""

    def __init__(self, files: dict[str, str], binaries: frozenset[str] = frozenset()) -> None:
        """Stores virtual repository files."""
        self._files = files
        self._binaries = binaries

    def list_paths(self) -> tuple[str, ...]:
        """Returns sorted virtual paths."""
        return tuple(sorted(self._files))

    def abs_path(self, rel_path: str) -> Path:
        """Returns a synthetic path under /repo."""
        return Path("/repo") / rel_path

    def is_binary(self, rel_path: str) -> bool:
        """Reports whether rel_path is marked binary."""
        return rel_path in self._binaries

    def iter_chunks(self, rel_path: str) -> Iterator[str]:
        """Yields the virtual text body."""
        yield self._files[rel_path]

    def read_small_text(self, rel_path: str) -> str | None:
        """Returns the virtual text body."""
        return self._files[rel_path]


class ProofTest(unittest.TestCase):
    """Covers true positives and zero-false-positive guards across proof predicates."""

    K_TEST_SIZE = "small"

    def test_unlinked_file_reports_orphan_and_skips_referenced_or_globbed(self) -> None:
        source = _MemorySource({
            "CMakeLists.txt": 'file(GLOB SRC "source/gen_*.cpp")\nadd_library(x source/used.cpp)\n',
            "source/used.cpp": "int used() { return 1; }\n",
            "source/gen_one.cpp": "int gen() { return 2; }\n",
            "source/orphan_internal.hpp": "#pragma once\n",
        })
        index = build_index(Path("/repo"), source, default_adapters())
        found = [entry.rel_path for entry in unlinked_files(index)]
        self.assertEqual(found, ["source/orphan_internal.hpp"])

    def test_unlinked_doc_reports_orphan_doc_and_keeps_linked_and_archive(self) -> None:
        source = _MemorySource({
            "docs/README.md": "See [guide](guides/used.md).\n",
            "docs/guides/used.md": "# Used\n",
            "docs/guides/orphan_page.md": "# Orphan\n",
            "docs/archive/old_note.md": "# Old\n",
        })
        index = build_index(Path("/repo"), source, default_adapters())
        found = [entry.rel_path for entry in unlinked_docs(index)]
        self.assertEqual(found, ["docs/guides/orphan_page.md"])

    def test_unity_meta_guid_links_script_and_orphan_meta_is_flagged(self) -> None:
        guid_used = "a" * 32
        guid_dead = "b" * 32
        source = _MemorySource({
            "Assets/Main.unity": f"m_Script: {{fileID: 11500000, guid: {guid_used}, type: 3}}\n",
            "Assets/Scripts/Player.cs": "class Player {}\n",
            "Assets/Scripts/Player.cs.meta": f"fileFormatVersion: 2\nguid: {guid_used}\n",
            "Assets/Scripts/DeadScript.cs": "class DeadScript {}\n",
            "Assets/Scripts/DeadScript.cs.meta": f"fileFormatVersion: 2\nguid: {guid_dead}\n",
            "Assets/Scripts/Missing.cs.meta": "fileFormatVersion: 2\nguid: " + ("c" * 32) + "\n",
        })
        index = build_index(Path("/repo"), source, default_adapters())
        self.assertEqual([e.rel_path for e in unlinked_files(index)], ["Assets/Scripts/DeadScript.cs"])
        self.assertEqual([e.rel_path for e in orphan_unity_metas(index)], ["Assets/Scripts/Missing.cs.meta"])

    def test_unused_python_private_catches_dead_helper_and_skips_externally_referenced(self) -> None:
        source = _MemorySource({
            "pkg/__init__.py": "from pkg.mod import _shared\n",
            "pkg/mod.py": (
                "def _dead_helper() -> int:\n    return 1\n\n"
                "def _shared() -> int:\n    return 2\n\n"
                "def _used_locally() -> int:\n    return 3\n\n"
                "def public() -> int:\n    return _used_locally()\n"
            ),
        })
        index = build_index(Path("/repo"), source, default_adapters())
        found = [item.name for item in unused_python_privates(index)]
        self.assertEqual(found, ["_dead_helper"])

    def test_cpp_header_rules_catch_self_paired_dead_header_and_report_test_only(self) -> None:
        source = _MemorySource({
            "applications/app/source/dead_panel.hpp": "#pragma once\n",
            "applications/app/source/dead_panel.cpp": '#include "dead_panel.hpp"\n',
            "modules/core/a/include/A/unwired.hpp": "#pragma once\n",
            "modules/core/a/include/A/memory_fake.hpp": "#pragma once\n",
            "tests/core/test_a.cpp": '#include "A/unwired.hpp"\n#include "A/memory_fake.hpp"\n',
            "docs/agent/2026_01_01_OLD/REPORT.md": "Touched dead_panel.hpp\n",
        })
        index = build_index(Path("/repo"), source, default_adapters(), is_closed_repo=True)
        self.assertEqual([e.rel_path for e in unlinked_cpp_headers(index)], ["applications/app/source/dead_panel.hpp"])
        self.assertEqual([e.rel_path for e in unwired_cpp_headers(index)], ["modules/core/a/include/A/unwired.hpp"])


if __name__ == "__main__":
    unittest.main()
