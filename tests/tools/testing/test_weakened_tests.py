# test_weakened_tests.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what a change is said to take away from the tests, on files in memory."""

from __future__ import annotations

import unittest
from pathlib import Path

from sushicore.tools.testing.weakened_tests import weakenings

K_PATH = Path("tests/test_a.py")
K_OTHER = Path("tests/test_b.py")
K_TWO = "def test_one():\n    assert f() == 1\n    assert g() == 2\n"
K_ONE = "def test_one():\n    assert f() == 1\n"


class WeakeningTest(unittest.TestCase):
    """Lists the lost cases, the lost assertions and the new skips, and nothing else."""
    K_TEST_SIZE = "small"

    def test_a_case_that_asserts_less_is_listed(self) -> None:
        self.assertEqual(weakenings({K_PATH: K_TWO}, {K_PATH: K_ONE}), ["test_one had 2 assertions and has 1"])

    def test_a_case_that_is_gone_is_listed(self) -> None:
        self.assertEqual(weakenings({K_PATH: K_TWO}, {}), ["test_one is gone, with 2 assertions"])

    def test_a_moved_a_renamed_and_a_stronger_case_are_not_listed(self) -> None:
        self.assertEqual(weakenings({K_PATH: K_TWO}, {K_OTHER: K_TWO}), [])
        self.assertEqual(weakenings({K_PATH: K_TWO}, {K_PATH: K_TWO.replace("test_one", "test_two")}), [])
        self.assertEqual(weakenings({K_PATH: K_ONE}, {K_PATH: K_TWO}), [])

    def test_a_new_skip_is_listed_in_each_language_and_an_old_one_is_not(self) -> None:
        skips = {
            K_PATH: "@pytest.mark.skip(reason='later')",
            Path("tests/test_a.cpp"): "GTEST_SKIP();",
            Path("tests/a.test.ts"): "it.skip('x', () => {",
            Path("tests/ATests.cs"): "[Ignore(\"later\")]",
            Path("tests/integration/main.rs"): "#[ignore]",
        }
        for path, line in skips.items():
            with self.subTest(path.suffix):
                self.assertEqual(weakenings({path: ""}, {path: f"{line}\n"}), [f"new skip: {line}"])
                self.assertEqual(weakenings({path: f"{line}\n"}, {path: f"  {line}\n"}), [])


if __name__ == "__main__":
    unittest.main()
