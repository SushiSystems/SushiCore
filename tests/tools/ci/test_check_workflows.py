# test_check_workflows.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the rules of tools/ci/check_workflows.py on workflow text held in memory, and its command line on a temporary tree."""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path


from sushicore.tools.checking.checker import run  # noqa: E402
from sushicore.tools.checking.source_file import SourceFile  # noqa: E402
from sushicore.tools.ci.check_workflows import (  # noqa: E402
    K_CHECKER,
    rule_check_command_missing,
    rule_duplicate_key,
    rule_platform_missing,
)

K_WORKFLOW = Path(".github/workflows/ci.yml")
K_DUPLICATE_IF = (
    "jobs:\n  a:\n    steps:\n      - uses: x\n        if: one\n        with:\n          k: v\n"
    "        if: two\n      - name: n\n        if: three\n"
)
K_CHECK_JOB = (
    "on: [push]\njobs:\n  checks:\n    strategy:\n      matrix:\n        os: {os}\n"
    "    runs-on: ${{{{ matrix.os }}}}\n    steps:\n      - run: python -m sushicore.tools check .\n"
)
K_ECHO_JOB = (
    "jobs:\n  build:\n    runs-on: ubuntu-latest\n    steps:\n"
    "      - run: echo \"python -m sushicore.tools check .\"\n"
)
K_CALLER = (
    "on: [push]\njobs:\n  ci:\n    uses: ./.github/workflows/ci.yml\n"
    "  publish:\n    runs-on: ubuntu-latest\n"
)
K_TWO_JOBS = (
    "jobs:\n  checks:\n    runs-on: [self-hosted, windows-x64]\n    steps:\n      - run: |\n"
    "          pip install .\n          python -m sushicore.tools check .\n"
    "  linux:\n    runs-on: ubuntu-24.04\n    steps:\n      - run: 'python -m sushicore.tools check .'\n"
)
K_NO_COMMAND = "no job runs 'python -m sushicore.tools check' or calls a workflow of this repository"


def _found(text: str) -> list[tuple[str, int]]:
    """Returns the message and line of each duplicate-key issue a workflow text yields."""
    return [(issue.message, issue.line) for issue in rule_duplicate_key(SourceFile(K_WORKFLOW, text))]


def _command_issues(text: str) -> list[tuple[int, str]]:
    """Returns the line and message of each issue the check-command rule yields for a workflow text."""
    return [(issue.line, issue.message) for issue in rule_check_command_missing(SourceFile(K_WORKFLOW, text))]


def _platform_issues(text: str) -> list[tuple[int, str]]:
    """Returns the line and message of each issue the platform rule yields for a workflow text."""
    return [(issue.line, issue.message) for issue in rule_platform_missing(SourceFile(K_WORKFLOW, text))]


class DuplicateKeyTest(unittest.TestCase):
    """Covers a mapping key written twice in one block mapping, and the lines that are not keys."""
    K_TEST_SIZE = "small"

    def test_reports_a_key_written_twice_in_one_step(self) -> None:
        self.assertEqual(_found(K_DUPLICATE_IF), [("key 'if' appears twice in one mapping", 8)])

    def test_the_same_key_in_separate_steps_and_jobs_is_not_a_duplicate(self) -> None:
        text = (
            "jobs:\n  a:\n    runs-on: x\n    steps:\n      - uses: x\n        with:\n          k: v\n"
            "      - uses: y\n        with:\n          k: v\n  b:\n    runs-on: x\n"
        )
        self.assertEqual(_found(text), [])

    def test_a_block_scalar_body_and_a_comment_are_not_keys(self) -> None:
        text = (
            "jobs:\n  a:\n    steps:\n      - name: n\n        run: |\n          if: not a key\n"
            "          if: still text\n        # if: commented\n        if: real\n"
        )
        self.assertEqual(_found(text), [])


class CheckCommandTest(unittest.TestCase):
    """Covers a job that runs the check command, one that only echoes it, and a call to a local workflow."""
    K_TEST_SIZE = "small"

    def test_a_job_that_runs_the_command_passes(self) -> None:
        self.assertEqual(_command_issues(K_CHECK_JOB.format(os="[ubuntu-latest]")), [])

    def test_a_job_that_only_echoes_the_command_is_reported_at_the_first_job(self) -> None:
        self.assertEqual(_command_issues(K_ECHO_JOB), [(2, K_NO_COMMAND)])

    def test_a_call_to_a_workflow_of_this_repository_passes(self) -> None:
        self.assertEqual(_command_issues(K_CALLER), [])


class PlatformTest(unittest.TestCase):
    """Covers the platforms a checking job runs on, through a matrix, a label list and a literal label."""
    K_TEST_SIZE = "small"

    def test_a_matrix_with_both_platforms_passes(self) -> None:
        self.assertEqual(_platform_issues(K_CHECK_JOB.format(os="[ubuntu-latest, windows-latest]")), [])

    def test_a_matrix_without_windows_is_reported_at_the_checking_job(self) -> None:
        self.assertEqual(_platform_issues(K_CHECK_JOB.format(os="[ubuntu-latest]")), [
            (3, "no job runs 'python -m sushicore.tools check' on windows"),
        ])

    def test_a_block_list_matrix_names_its_platforms(self) -> None:
        text = K_CHECK_JOB.format(os="\n          - windows-2022\n          - ubuntu-latest")
        self.assertEqual(_platform_issues(text), [])

    def test_two_checking_jobs_with_a_label_list_and_a_block_run_cover_both_platforms(self) -> None:
        self.assertEqual(_platform_issues(K_TWO_JOBS), [])

    def test_the_platform_of_a_job_that_does_not_check_does_not_count(self) -> None:
        text = K_CHECK_JOB.format(os="[ubuntu-latest]") + "  other:\n    runs-on: windows-latest\n"
        self.assertEqual(len(_platform_issues(text)), 1)

    def test_a_workflow_without_a_checking_job_is_left_to_the_command_rule(self) -> None:
        self.assertEqual(_platform_issues(K_CALLER), [])


class ShellTest(unittest.TestCase):
    """Runs the command line on a tree on disk, so the folder and the file suffixes the shell reads reach the rule."""
    K_TEST_SIZE = "medium"

    def test_cli_reads_the_workflow_files_of_the_folder_only(self) -> None:
        """Reports the duplicate in a workflow file, and reads nothing from a root without the folder or from other files."""
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder) / "repo"
            bare = Path(folder) / "bare"
            for path, text in {
                repo / ".github" / "workflows" / "ci.yml": K_DUPLICATE_IF,
                repo / ".github" / "workflows" / "notes.txt": K_DUPLICATE_IF,
                bare / "README.md": "no workflows here\n",
            }.items():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = run(K_CHECKER, [str(repo), str(bare), "--rule", "rule_duplicate_key"])
            self.assertEqual(code, 1)
            self.assertEqual(output.getvalue().splitlines(), [
                ".github/workflows/ci.yml:8: rule_duplicate_key: key 'if' appears twice in one mapping",
            ])


if __name__ == "__main__":
    unittest.main()
