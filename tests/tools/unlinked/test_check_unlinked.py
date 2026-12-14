# test_check_unlinked.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the check_unlinked command-line checker end to end on temporary repositories."""

from __future__ import annotations

import contextlib
import dataclasses
import io
import tempfile
import unittest
from pathlib import Path

from sushicore.tools.checking.checker import run
from sushicore.tools.unlinked.check_unlinked import K_CHECKER, collect, rule_orphan_unity_meta


class CheckUnlinkedTest(unittest.TestCase):
    """Runs K_CHECKER over temporary repositories to verify exit codes and output format."""

    K_TEST_SIZE = "small"

    def setUp(self) -> None:
        """Creates a temporary repository directory cleaned up after each test."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def _run(self, *extra: str) -> tuple[int, str]:
        """Runs K_CHECKER on self.root and returns exit code and captured stdout."""
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = run(K_CHECKER, [str(self.root), *extra])
        return code, output.getvalue()

    def test_clean_repo_exits_zero(self) -> None:
        (self.root / "README.md").write_text("# Demo\n", encoding="utf-8")
        (self.root / "pkg").mkdir()
        (self.root / "pkg" / "__init__.py").write_text("from pkg import core\n", encoding="utf-8")
        (self.root / "pkg" / "core.py").write_text("def run() -> int:\n    return 1\n", encoding="utf-8")
        self.assertEqual(self._run(), (0, ""))

    def test_orphan_file_and_dead_private_fail_with_rule_names(self) -> None:
        (self.root / "pkg").mkdir()
        (self.root / "pkg" / "__init__.py").write_text("from pkg import core\n", encoding="utf-8")
        (self.root / "pkg" / "core.py").write_text("def _dead() -> None:\n    pass\n", encoding="utf-8")
        (self.root / "pkg" / "orphan_mod.py").write_text("X = 1\n", encoding="utf-8")
        code, output = self._run()
        self.assertEqual(code, 1)
        self.assertIn("rule_unlinked_file", output)
        self.assertIn("rule_unused_python_private", output)

    def test_meta_of_untracked_target_on_disk_is_not_orphan(self) -> None:
        (self.root / "Assets").mkdir()
        (self.root / "Assets" / "Pack.unitypackage").write_bytes(b"\x00")
        (self.root / "Assets" / "Pack.unitypackage.meta").write_text("guid: x\n", encoding="utf-8")
        (self.root / "Assets" / "Gone.cs.meta").write_text("guid: y\n", encoding="utf-8")
        index = next(iter(collect([self.root])))
        untracked = dataclasses.replace(
            index,
            files=tuple(e for e in index.files if e.rel_path != "Assets/Pack.unitypackage"),
        )
        messages = [issue.message for issue in rule_orphan_unity_meta(untracked)]
        self.assertEqual(len(messages), 1)
        self.assertIn("Gone.cs.meta", messages[0])

    def test_report_mode_exits_zero_with_counts(self) -> None:
        (self.root / "orphan.txt").write_text("nothing\n", encoding="utf-8")
        code, output = self._run("--report")
        self.assertEqual(code, 0)
        self.assertIn("rule_unlinked_file: 1", output)


if __name__ == "__main__":
    unittest.main()
