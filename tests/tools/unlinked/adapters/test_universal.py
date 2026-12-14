# test_universal.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests UniversalAdapter root classification and config/f-string glob extraction."""

from __future__ import annotations

import unittest
from pathlib import Path

from sushicore.tools.unlinked.adapters.universal import UniversalAdapter
from sushicore.tools.unlinked.model import FileEntry


class UniversalAdapterTest(unittest.TestCase):
    """Covers universal roots, history exemptions and quoted glob extraction."""

    K_TEST_SIZE = "small"

    def test_roots_cover_metadata_history_and_tool_checkers(self) -> None:
        adapter = UniversalAdapter()
        for rel in (
            "README.md",
            "docs/archive/old.md",
            "tools/checking/check_foo.py",
            ".github/workflows/ci.yml",
            "modules/adapter/postgres/control_migrations/0002_init.sql",
        ):
            entry = FileEntry(0, rel, Path("/repo") / rel, False)
            self.assertTrue(adapter.is_root(entry, frozenset({rel})))

    def test_agent_instruction_files_and_vendored_folders_are_roots_at_any_depth(self) -> None:
        adapter = UniversalAdapter()
        for rel in (
            "apps/web/CLAUDE.md",
            "modules/core/AGENTS.md",
            "Assets/ThirdParty/Lib/Foo.cs",
            "Assets/Thirdparty/Foo.cs",
            "src/third-party/foo.js",
            "src/Vendor/foo.js",
        ):
            entry = FileEntry(0, rel, Path("/repo") / rel, False)
            self.assertTrue(adapter.is_root(entry, frozenset({rel})), rel)

    def test_extracts_specific_templates_and_ignores_bare_wildcards(self) -> None:
        adapter = UniversalAdapter()
        doc = FileEntry(0, "docs/spice/README.md", Path("/repo/docs/spice/README.md"), False)
        script = FileEntry(1, "cli/export.py", Path("/repo/cli/export.py"), False)
        doc_globs = adapter.extract_globs(doc, "Writes `<block>_ac.csv` and `<name>.csv`.\n")
        self.assertEqual([(g.base_dir, g.pattern) for g in doc_globs], [("docs/spice", "*_ac.csv")])
        py_globs = adapter.extract_globs(script, 'a = f"check_{name}.py"\nb = f"{x}.hpp"\nc = "*pp"\n')
        self.assertEqual([(g.base_dir, g.pattern) for g in py_globs], [("cli", "check_*.py")])


if __name__ == "__main__":
    unittest.main()
