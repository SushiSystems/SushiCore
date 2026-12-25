# test_check_sushicore_pin.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the sushicore pin checker on repositories written to a temporary folder."""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path


from sushicore.tools.checking.check_sushicore_pin import K_CHECKER, settings_minimum  # noqa: E402
from sushicore.tools.checking.checker import run  # noqa: E402


class SushicorePinTest(unittest.TestCase):
    """Runs the checker's command line over a repository built for each case."""

    K_TEST_SIZE = "small"

    def setUp(self) -> None:
        """Makes an empty repository folder that the test deletes afterwards."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def _check(self, requirement: str) -> tuple[int, str]:
        """Writes cli/pyproject.toml requiring *requirement*, runs the checker, returns code and output."""
        target = self.root / "cli" / "pyproject.toml"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f'[project]\nname = "x"\ndependencies = ["typer>=0.9", "{requirement}"]\n', encoding="utf-8")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = run(K_CHECKER, [str(self.root)])
        return code, output.getvalue()

    def test_a_lower_bound_alone_passes(self) -> None:
        self.assertEqual(self._check("sushicore>=0.17.1"), (0, ""))

    def test_an_upper_bound_fails(self) -> None:
        code, output = self._check("sushicore>=0.16.2,<0.17")
        self.assertEqual(code, 1)
        self.assertIn("rule_no_upper_bound", output)

    def test_a_compatible_release_or_exact_pin_fails(self) -> None:
        self.assertEqual(self._check("sushicore~=0.17")[0], 1)

    def test_another_package_with_an_upper_bound_is_not_judged(self) -> None:
        self.assertEqual(self._check("sushicorex<2")[0], 0)

    def _settings(self, minimum: str) -> None:
        """Writes tools/settings.py setting K_TOOLING_MINIMUM_VERSION to *minimum*."""
        (self.root / "tools").mkdir()
        (self.root / "tools" / "settings.py").write_text(
            f"K_TOOLING_MINIMUM_VERSION = '{minimum}'\n", encoding="utf-8")

    def _constraints(self, release: str, name: str = "sushicore") -> None:
        """Writes .github/constraints.txt fixing sushicore, spelled *name*, at *release*."""
        (self.root / ".github").mkdir(exist_ok=True)
        (self.root / ".github" / "constraints.txt").write_text(
            f"# The release of CI.\n{name}=={release}\n", encoding="utf-8")

    def test_a_ci_release_below_the_cli_bound_fails(self) -> None:
        """Four repositories raised the bound alone, and pip refused the pair in every CI job."""
        self._constraints("0.9.1")
        code, output = self._check("sushicore>=0.10.0")
        self.assertEqual((code, "rule_ci_installs_the_bound" in output), (1, True))

    def test_a_ci_release_at_or_above_the_cli_bound_passes(self) -> None:
        self._constraints("0.10.1")
        self.assertEqual(self._check("sushicore>=0.10.0"), (0, ""))

    def test_a_ci_candidate_of_the_bound_is_below_it(self) -> None:
        for candidate in ("0.29.0rc1", "0.29.0-rc1", "0.29.0.dev3"):
            with self.subTest(candidate):
                self._constraints(candidate)
                code, output = self._check("sushicore>=0.29.0")
                self.assertEqual((code, "rule_ci_installs_the_bound" in output), (1, True))

    def test_a_bound_is_read_whatever_the_case_of_the_name(self) -> None:
        self._constraints("0.28.0")
        code, output = self._check("SushiCore>=0.29.0")
        self.assertEqual((code, "rule_ci_installs_the_bound" in output), (1, True))

    def test_a_ci_release_without_its_last_zero_equals_the_bound(self) -> None:
        self._constraints("0.10")
        self.assertEqual(self._check("sushicore>=0.10.0"), (0, ""))

    def test_the_package_is_found_under_every_spelling_pip_takes(self) -> None:
        self._constraints("0.9.1", name="SushiCore")
        self.assertEqual(self._check("sushicore>=0.10.0")[0], 1)

    def test_a_minimum_that_differs_from_the_cli_pin_fails(self) -> None:
        self._settings("0.10.2")
        code, output = self._check("sushicore>=0.20.0")
        self.assertEqual((code, "rule_minimum_is_the_pin" in output), (1, True))

    def test_a_minimum_equal_to_the_cli_pin_passes(self) -> None:
        self._settings("0.20")
        self.assertEqual(self._check("sushicore>=0.20.0"), (0, ""))

    def test_the_root_project_is_the_pin_without_a_cli_folder(self) -> None:
        self._settings("0.10.2")
        (self.root / "pyproject.toml").write_text(
            '[project]\nname = "x"\ndependencies = ["sushicore>=0.20.0"]\n', encoding="utf-8")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = run(K_CHECKER, [str(self.root)])
        self.assertEqual(code, 1)

    def test_the_root_project_is_not_the_pin_beside_a_cli_folder(self) -> None:
        self._settings("0.20.0")
        (self.root / "pyproject.toml").write_text(
            '[project]\nname = "x"\ndependencies = ["sushicore>=0.10.2"]\n', encoding="utf-8")
        self.assertEqual(self._check("sushicore>=0.20.0"), (0, ""))


class SettingsMinimumTest(unittest.TestCase):
    """Covers how the minimum version is read from a settings text without running it."""

    K_TEST_SIZE = "small"

    def test_the_assigned_string_is_read(self) -> None:
        self.assertEqual(settings_minimum("K_X = 1\nK_TOOLING_MINIMUM_VERSION = '0.20.0'\n"), "0.20.0")

    def test_a_text_without_the_constant_gives_none(self) -> None:
        self.assertIsNone(settings_minimum("K_X = 1\n"))


if __name__ == "__main__":
    unittest.main()
