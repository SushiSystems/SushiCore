# test_check_duplication.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that the duplication checker reads a change against what the remote holds, prints and never fails."""

from __future__ import annotations

import contextlib
import io
import unittest

from sushicore.tools.checking.checker import run
from sushicore.tools.duplication.check_duplication import K_CHECKER
from tests.tools.repo_builder import Repo

K_BODY = "".join(f"    total{index} = scale * values[{index}] + offset\n" for index in range(12))


class CommandTest(unittest.TestCase):
    """Runs the checker's command line on a repository on disk."""
    K_TEST_SIZE = "medium"

    def setUp(self) -> None:
        self.repo = Repo()
        self.addCleanup(self.repo.close)

    def _run(self) -> tuple[int, str]:
        """Returns the exit code and the output of the checker."""
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = run(K_CHECKER, [str(self.repo.root)])
        return code, output.getvalue()

    def test_a_copy_in_the_change_is_a_note_and_one_already_there_is_not(self) -> None:
        self.repo.write("a.py", f"def f():\n{K_BODY}")
        self.repo.write("b.py", f"def g():\n{K_BODY}")
        self.repo.commit("first")
        self.assertEqual(self._run(), (0, ""))
        self.repo.write("c.py", f"def h():\n{K_BODY}")
        code, output = self._run()
        self.assertEqual(code, 0)
        self.assertTrue(output.startswith("note: c.py:2: advice_copied_code: lines 2 to 13 are also in a.py:2"), output)

    def test_a_folder_without_a_commit_is_not_read(self) -> None:
        self.repo.write("a.py", K_BODY)
        self.assertEqual(self._run(), (0, ""))


if __name__ == "__main__":
    unittest.main()
