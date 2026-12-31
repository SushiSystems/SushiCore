# test_clones.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the search for copied code on files in memory."""

from __future__ import annotations

import unittest
from pathlib import Path

from sushicore.tools.checking.source_file import SourceFile
from sushicore.tools.duplication.clones import clones_of, code_lines

K_BODY = "".join(f"    total{index} = scale * values[{index}] + offset;\n" for index in range(12))
K_A, K_B = Path("a.cpp"), Path("b.cpp")


def found(changed: dict[Path, frozenset[int]], texts: dict[Path, str]) -> list[tuple]:
    """Returns the places of each clone."""
    return [(clone.path, clone.first, clone.last, clone.other, clone.other_first, clone.other_last)
            for clone in clones_of(changed, [SourceFile(path, text) for path, text in texts.items()])]


class CloneTest(unittest.TestCase):
    """Finds the copies of changed lines and leaves the rest alone."""
    K_TEST_SIZE = "small"

    def test_a_changed_run_found_in_another_file_is_one_clone_of_the_whole_run(self) -> None:
        self.assertEqual(found({K_B: frozenset({5})}, {K_A: "int f() {\n" + K_BODY, K_B: "void g() {\n\n" + K_BODY}),
                         [(K_B, 3, 14, K_A, 2, 13)])

    def test_a_copy_that_no_changed_line_touches_is_not_reported(self) -> None:
        self.assertEqual(found({K_B: frozenset({1})}, {K_A: K_BODY, K_B: "int x;\nint y;\nint z;\n" + K_BODY}), [])

    def test_a_run_below_the_floor_is_not_reported(self) -> None:
        short = "".join(K_BODY.splitlines(keepends=True)[:7])
        self.assertEqual(found({K_B: frozenset({1})}, {K_A: short, K_B: short}), [])

    def test_a_copy_inside_one_file_is_reported_once(self) -> None:
        text = K_BODY + "int between;\n" + K_BODY
        self.assertEqual(len(found({K_A: frozenset(range(1, 26))}, {K_A: text})), 1)

    def test_a_pair_of_changed_files_is_reported_once(self) -> None:
        every = frozenset(range(1, 13))
        self.assertEqual(len(found({K_A: every, K_B: every}, {K_A: K_BODY, K_B: K_BODY})), 1)

    def test_imports_comments_and_lone_braces_are_no_code(self) -> None:
        text = "// a\n#include <a>\nimport os\nfrom a import b\n\n{\n}\nint x;\n"
        self.assertEqual([line.number for line in code_lines(text)], [8])


if __name__ == "__main__":
    unittest.main()
