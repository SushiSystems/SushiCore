# test_own_source.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the choice of the sushicore package that checks a root."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sushicore.tools import check_all, own_source


class SourceEnvironmentTest(unittest.TestCase):
    """Covers the import path given to the relaunched check."""

    K_TEST_SIZE = "small"

    def test_the_source_folder_comes_first_on_the_import_path(self) -> None:
        source = Path("repo") / "source"
        environment = own_source.source_environment({"PYTHONPATH": "earlier"}, source)
        self.assertEqual(environment["PYTHONPATH"], f"{source}{os.pathsep}earlier")


K_FAKE_CHECK_ALL = """import sys
from pathlib import Path

print("source check_all ran from " + str(Path(__file__).resolve()))
sys.exit(7)
"""


class OwnSourceTest(unittest.TestCase):
    """Covers the run inside a repository that holds the sushicore package as source."""

    K_TEST_SIZE = "medium"

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()

    def _hold_package(self) -> Path:
        """Writes a sushicore package under source/ whose check_all prints and exits 7."""
        package = self.root / "source" / "sushicore"
        (package / "tools").mkdir(parents=True)
        (package / "__init__.py").write_text("", encoding="utf-8")
        (package / "tools" / "__init__.py").write_text("", encoding="utf-8")
        (package / "tools" / "check_all.py").write_text(K_FAKE_CHECK_ALL, encoding="utf-8")
        return package

    def test_a_root_without_the_package_runs_with_the_running_one(self) -> None:
        self.assertIsNone(own_source.own_source(self.root, own_source.K_RUNNING_PACKAGE))

    def test_a_root_whose_package_is_the_running_one_is_not_launched_again(self) -> None:
        package = self._hold_package()
        self.assertIsNone(own_source.own_source(self.root, package))

    def test_a_root_holding_another_package_names_its_source(self) -> None:
        self._hold_package()
        self.assertEqual(own_source.own_source(self.root, own_source.K_RUNNING_PACKAGE), self.root / "source")

    def test_the_checks_import_from_the_source_of_the_root(self) -> None:
        self._hold_package()
        with mock.patch.object(own_source.subprocess, "run", wraps=own_source.subprocess.run) as run:
            code = check_all.main([str(self.root)])
        environment = run.call_args.kwargs["env"]
        self.assertEqual((code, environment["PYTHONPATH"].split(os.pathsep)[0]), (7, str(self.root / "source")))
