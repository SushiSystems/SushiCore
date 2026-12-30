# test_repo_settings.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests how the settings of the repository being checked are found."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sushicore.tools.repo_settings import K_ROOT_VARIABLE, K_SETTINGS, settings_path


def _repository(folder: Path) -> Path:
    """Writes a settings file below *folder* and returns its path."""
    path = folder / K_SETTINGS
    path.parent.mkdir(parents=True)
    path.write_text("K_X = 1\n", encoding="utf-8")
    return path


class SettingsPathTest(unittest.TestCase):
    """Covers where the settings are looked for, on a temporary tree."""

    K_TEST_SIZE = "medium"

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_the_nearest_settings_at_or_above_the_start_are_found(self) -> None:
        found = _repository(self.root)
        inner = self.root / "docs" / "guides"
        inner.mkdir(parents=True)
        self.assertEqual(settings_path(inner, {}), found)

    def test_the_variable_names_the_repository_over_the_start(self) -> None:
        named = _repository(self.root / "named")
        _repository(self.root / "start")
        environment = {K_ROOT_VARIABLE: str(self.root / "named")}
        self.assertEqual(settings_path(self.root / "start", environment), named)

    def test_no_settings_raise_naming_where_it_looked(self) -> None:
        with self.assertRaisesRegex(ImportError, "no tools/settings.py"):
            settings_path(self.root, {K_ROOT_VARIABLE: str(self.root)})


if __name__ == "__main__":
    unittest.main()
