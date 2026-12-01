# test_case_additions.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests tools/testing/case_additions.py: its rules on the text of each file in memory."""

from __future__ import annotations

import unittest
from pathlib import Path

from sushicore.tools.testing.case_additions import new_case_names, under_test_folders

K_ONE = "TEST(Small_A, One) {\n  EXPECT_TRUE(f());\n}\n"
K_TWO = "TEST(Small_A, Two) {\n  EXPECT_TRUE(f());\n}\n"
K_CASE = Path("tests/core/test_a.cpp")
K_OTHER_CASE = Path("tests/core/test_b.cpp")


class TestAddedCases(unittest.TestCase):
    """Works out which cases a change adds, from the text of the files before and after."""
    K_TEST_SIZE = "small"

    def test_names_the_cases_a_commit_adds(self) -> None:
        self.assertEqual(new_case_names({K_CASE: K_ONE}, {K_CASE: K_ONE + "\n" + K_TWO}), ["Small_A.Two"])

    def test_a_case_moved_between_files_adds_nothing(self) -> None:
        self.assertEqual(new_case_names({K_CASE: K_ONE}, {K_CASE: "", K_OTHER_CASE: K_ONE}), [])

    def test_a_renamed_suite_or_an_edited_body_adds_nothing(self) -> None:
        renamed = K_ONE.replace("Small_A", "Small_Renamed")
        edited = renamed.replace("f()", "g()")
        self.assertEqual(new_case_names({K_CASE: K_ONE}, {K_CASE: renamed}), [])
        self.assertEqual(new_case_names({K_CASE: renamed}, {K_CASE: edited}), [])

    def test_a_new_name_with_a_new_body_is_listed(self) -> None:
        edited = K_ONE.replace("Small_A", "Small_Renamed").replace("f()", "g()")
        self.assertEqual(new_case_names({K_CASE: edited},
                                        {K_CASE: edited + "\n" + K_TWO.replace("f()", "h()")}), ["Small_A.Two"])

    def test_a_copy_under_a_new_name_counts_because_the_original_stays(self) -> None:
        self.assertEqual(new_case_names({K_CASE: K_ONE}, {K_CASE: K_ONE + "\n" + K_ONE.replace("One", "OneAgain")}),
                         ["Small_A.OneAgain"])

    def test_a_benchmark_case_adds_nothing(self) -> None:
        self.assertEqual(new_case_names({}, {K_OTHER_CASE: "TEST(Benchmark_A, Run) {\n}\n"}), [])

    def test_only_files_under_the_test_folders_are_listed(self) -> None:
        self.assertEqual(under_test_folders(["tests/core/test_b.cpp", "tools/test_c.cpp"]), [K_OTHER_CASE])

    def test_a_removed_case_is_not_an_addition(self) -> None:
        self.assertEqual(new_case_names({K_CASE: K_ONE}, {K_CASE: ""}), [])


if __name__ == "__main__":
    unittest.main()
