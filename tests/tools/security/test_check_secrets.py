# test_check_secrets.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the secret checker: its shapes on text in memory, its command line on a repository on disk.

Every sample is put together here, so that no file of this repository holds the shape of a secret.
"""

from __future__ import annotations

import contextlib
import io
import unittest
from pathlib import Path

from sushicore.tools.checking.checker import run
from sushicore.tools.checking.source_file import SourceFile
from sushicore.tools.security.check_secrets import (
    K_CANDIDATE,
    K_CHECKER,
    K_TOKENS,
    rule_issued_token,
    rule_private_key,
)
from tests.tools.repo_builder import Repo

K_SAMPLES = {
    "GitHub token": "ghp" + "_" + "a1B2" * 9,
    "GitLab token": "glpat" + "-" + "a1B2" * 5,
    "AWS access key": "AKIA" + "Q2W3" * 4,
    "Google API key": "AIza" + "a1B2c" * 7,
    "Slack token": "xoxb" + "-123456789012-" + "a1B2" * 6,
    "Anthropic key": "sk-ant" + "-api03-" + "a1B2" * 23,
    "OpenAI key": "sk-proj" + "-" + "a1B2" * 12,
    "Stripe key": "sk_live" + "_" + "a1B2" * 6,
    "npm token": "npm" + "_" + "a1B2" * 9,
    "PyPI token": "pypi-AgE" + "a1B2" * 14,
    "Hugging Face token": "hf" + "_" + "a1B2" * 8 + "xY",
    "SendGrid key": "SG" + "." + "a1" * 11 + "." + "a1B" * 14 + "c",
    "DigitalOcean token": "dop_v1" + "_" + "a1b2" * 16,
}
K_KEY_HEAD = "-----BEGIN " + "RSA PRIVATE KEY-----"


def lines(rule, text: str) -> list[int]:
    """Returns the line of each issue a rule finds in a text."""
    return [issue.line for issue in rule(SourceFile(Path("a.txt"), text))]


class ShapeTest(unittest.TestCase):
    """Runs both rules on text they must report and on text they must not."""
    K_TEST_SIZE = "small"

    def test_each_kind_of_token_is_reported_once_and_never_repeated(self) -> None:
        self.assertEqual(set(K_SAMPLES), set(K_TOKENS))
        for kind, sample in K_SAMPLES.items():
            with self.subTest(kind):
                found = list(rule_issued_token(SourceFile(Path("a.txt"), f"x = 1\nkey = \"{sample}\"\n")))
                self.assertEqual([issue.line for issue in found], [2])
                self.assertIn(kind, found[0].message)
                self.assertNotIn(sample, found[0].message)
                self.assertRegex(sample, K_CANDIDATE)

    def test_a_prefix_a_placeholder_and_the_sample_of_the_manual_are_no_token(self) -> None:
        text = "ghp_ and ghp_<token> and " + "AKIA" + "IOSFODNN7EXAMPLE and npm_config_registry"
        self.assertEqual(lines(rule_issued_token, text), [])

    def test_a_key_with_its_text_is_reported_on_disk_lines_and_in_a_string(self) -> None:
        body = "MIIEpAIBAAKCAQEA" * 4
        self.assertEqual(lines(rule_private_key, f"a\n{K_KEY_HEAD}\n{body}\n"), [2])
        self.assertEqual(lines(rule_private_key, f'key = "{K_KEY_HEAD}\\n{body}"'), [1])

    def test_a_page_that_names_the_opening_line_holds_no_key(self) -> None:
        self.assertEqual(lines(rule_private_key, f"A key starts with `{K_KEY_HEAD}` and its text follows.\n"), [])


class CommandTest(unittest.TestCase):
    """Runs the checker's command line on a repository on disk."""
    K_TEST_SIZE = "medium"

    def test_the_command_reads_untracked_files_and_leaves_out_vendored_and_ignored_ones(self) -> None:
        repo = Repo()
        self.addCleanup(repo.close)
        for name in ("a.py", "third_party/b.py", "ignored.env"):
            repo.write(name, f"key = '{K_SAMPLES['GitHub token']}'\n")
        repo.write(".gitignore", "*.env\n")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = run(K_CHECKER, [str(repo.root)])
        self.assertEqual((code, [line.split(" ")[0] for line in output.getvalue().splitlines()]), (1, ["a.py:1:"]))


if __name__ == "__main__":
    unittest.main()
