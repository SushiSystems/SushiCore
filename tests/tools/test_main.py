# test_main.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the command line of the shared tools."""

from __future__ import annotations

import contextlib
import io
import unittest
from unittest import mock

from sushicore.tools import __main__ as tools_main


class CommandTest(unittest.TestCase):
    """Covers what each command hands on, and the usage error."""

    K_TEST_SIZE = "small"

    def test_an_unknown_or_missing_command_prints_the_usage(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()) as errors:
            codes = [tools_main.main([]), tools_main.main(["build"])]
        self.assertEqual(codes, [tools_main.K_EXIT_USAGE, tools_main.K_EXIT_USAGE])
        self.assertEqual(errors.getvalue().count("usage:"), 2)

    def test_each_command_hands_its_arguments_to_its_runner(self) -> None:
        with (mock.patch("sushicore.tools.check_all.main", return_value=0) as check,
              mock.patch("sushicore.tools.hooks.install_hooks.main", return_value=0) as install):
            codes = [tools_main.main(["check", "."]), tools_main.main(["install-hooks", "."])]
        self.assertEqual(codes, [0, 0])
        check.assert_called_once_with(["."])
        install.assert_called_once_with(["."])


if __name__ == "__main__":
    unittest.main()
