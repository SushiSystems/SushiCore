# test_added_tests.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests tools/testing/added_tests.py: its rules on the text of each file in memory, its listing once on a throwaway repository."""

from __future__ import annotations

import contextlib
import io
import sys
import unittest
from pathlib import Path


from sushicore.tools.testing.added_tests import main, new_program_files  # noqa: E402
from tests.tools.repo_builder import Repo  # noqa: E402

K_ONE = "TEST(Small_A, One) {\n  EXPECT_TRUE(f());\n}\n"
K_TWO = "TEST(Small_A, Two) {\n  EXPECT_TRUE(f());\n}\n"
K_PROGRAM = "project_add_test_program({name} SOURCES test_a.cpp)\n"
K_BUILD = Path("tests/core/CMakeLists.txt")
K_NEW_BUILD = Path("tests/new/CMakeLists.txt")


class TestAddedPrograms(unittest.TestCase):
    """Works out which test programs a change adds, from the text of the build files before and after."""
    K_TEST_SIZE = "small"

    def test_the_first_program_of_a_folder_is_free(self) -> None:
        self.assertEqual(new_program_files({}, {K_BUILD: K_PROGRAM.format(name="core_one")}), [])

    def test_a_second_program_in_a_folder_is_named(self) -> None:
        self.assertEqual(new_program_files({K_BUILD: K_PROGRAM.format(name="core_one")},
                                           {K_BUILD: K_PROGRAM.format(name="core_one")
                                            + K_PROGRAM.format(name="core_two")}), [K_BUILD])

    def test_two_programs_in_a_new_build_file_are_named(self) -> None:
        self.assertEqual(new_program_files({}, {K_NEW_BUILD: K_PROGRAM.format(name="a")
                                                + K_PROGRAM.format(name="b")}), [K_NEW_BUILD])


class TestAddedCommand(unittest.TestCase):
    """Builds a repository with one base commit, then commits changes, and lists them with the command."""
    K_TEST_SIZE = "medium"

    def setUp(self) -> None:
        self.repo = Repo()
        self.repo.write("tests/core/test_a.cpp", K_ONE)
        self.repo.write("README.md", "x\n")
        self.base = self.repo.commit("base")

    def tearDown(self) -> None:
        self.repo.close()

    def test_the_list_prints_each_commit_that_adds_something(self) -> None:
        self.repo.write("tests/core/test_a.cpp", K_ONE + "\n" + K_TWO)
        self.repo.commit("feat: add a case")
        self.repo.write("README.md", "y\n")
        self.repo.commit("docs: change a page")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["--root", str(self.repo.root), "--base", self.base.sha])
        lines = out.getvalue().splitlines()
        self.assertEqual((code, len(lines), lines[0].endswith("feat: add a case"), lines[1].strip()),
                         (0, 2, True, "case Small_A.Two"))


if __name__ == "__main__":
    unittest.main()
