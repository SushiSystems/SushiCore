# test_check_benchmark_page.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the benchmark page checker: its rule on values, and its reading of trees on disk."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path


from sushicore.tools.checking.source_file import SourceFile  # noqa: E402
from sushicore.tools.documentation.check_benchmark_page import (  # noqa: E402
    collect,
    rule_benchmark_sections,
)

K_PAGE = Path("repo/docs/reference/BENCHMARKS.md")


def _found(text: str) -> list[tuple[int, str]]:
    """Returns the line and the claim of each finding in a page holding *text*."""
    return [(issue.line, issue.message.split(":")[0])
            for issue in rule_benchmark_sections(SourceFile(K_PAGE, text))]


class SectionOrderTest(unittest.TestCase):
    """Checks the order of the benchmark page's sections."""
    K_TEST_SIZE = "small"

    def test_a_section_out_of_order_is_reported(self) -> None:
        self.assertEqual(_found("# B\n\n## Method\n\n## Test bed\n"),
                         [(5, "'Test bed' comes before 'Method'")])

    def test_sections_in_order_with_others_between_them_are_clean(self) -> None:
        page = "# B\n\n## Summary\n\n## Test bed\n\n## W1\n\n## Results\n\n```\n## Method\n```\n"
        self.assertEqual(_found(page), [])


class CollectTest(unittest.TestCase):
    """Checks which page the checker reads from a tree on disk."""
    K_TEST_SIZE = "medium"

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def _write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_the_page_of_a_tree_is_read(self) -> None:
        self._write("docs/reference/BENCHMARKS.md", "# B\n")
        self.assertEqual([(page.path, page.text) for page in collect([self.root])],
                         [(self.root / "docs/reference/BENCHMARKS.md", "# B\n")])

    def test_a_tree_without_the_page_gives_nothing(self) -> None:
        self.assertEqual(list(collect([self.root])), [])

    def test_a_page_git_ignores_is_not_read(self) -> None:
        subprocess.run(["git", "-C", str(self.root), "init", "-q"], check=True)
        self._write(".gitignore", "BENCHMARKS.md\n")
        self._write("docs/reference/BENCHMARKS.md", "# B\n")
        self.assertEqual(list(collect([self.root])), [])


if __name__ == "__main__":
    unittest.main()
