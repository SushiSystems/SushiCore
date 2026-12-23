# test_check_backlog.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the backlog checker, which runs the tooling package's `backlog check`, and the bridge it loads it through."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock


from sushicore.tools.checking.checker import Issue  # noqa: E402
from sushicore.tools.documentation import tooling_bridge  # noqa: E402
from sushicore.tools.documentation.check_backlog import K_CHECKER, Repository, collect, read, rule_backlog  # noqa: E402

K_HAS_TOOLING = tooling_bridge.load("backlog", Path(__file__).resolve().parents[3]) is not None


K_TEST_SIZE = "small"

K_ROOT = Path("repo")


def _write(folder: str, files: dict[str, str]) -> Path:
    """Writes the files below a temporary root and returns the root."""
    root = Path(folder)
    for relative, text in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return root


class RegistrationTest(unittest.TestCase):
    """Covers the rule table."""

    def test_names_the_one_rule(self) -> None:
        """The rules of `backlog check` run as one."""
        self.assertEqual(sorted(K_CHECKER.rules), ["rule_backlog"])


class RuleTest(unittest.TestCase):
    """Covers what the rule says about the values the shell reads."""

    def test_a_repository_without_a_store_reports_nothing(self) -> None:
        self.assertEqual(list(rule_backlog(Repository(K_ROOT))), [])

    def test_a_store_that_was_not_checked_names_the_package_and_version(self) -> None:
        with (mock.patch.object(tooling_bridge, "K_PACKAGE", "acmetool"),
              mock.patch.object(tooling_bridge, "K_MINIMUM_VERSION", "1.2.3")):
            issues = list(rule_backlog(Repository(K_ROOT, has_backlog=True)))
        self.assertEqual([issue.path for issue in issues], [K_ROOT / "docs"])
        self.assertIn("install acmetool 1.2.3", issues[0].message)

    def test_names_the_missing_setting_when_no_package_is_configured(self) -> None:
        with mock.patch.object(tooling_bridge, "K_PACKAGE", ""):
            issues = list(rule_backlog(Repository(K_ROOT, has_backlog=True)))
        self.assertIn("K_TOOLING_PACKAGE", issues[0].message)

    def test_passes_on_the_faults_of_a_checked_store(self) -> None:
        fault = Issue(K_ROOT / "docs" / "backlog" / "BUILD.md", 4, "no such entry")
        self.assertEqual(list(rule_backlog(Repository(K_ROOT, True, (fault,)))), [fault])


class ShellTest(unittest.TestCase):
    """Covers what the shell reads from a tree on disk and asks of the tooling package."""

    K_TEST_SIZE = "medium"

    def test_a_repository_without_a_store_is_not_asked_for_the_tooling_package(self) -> None:
        asked: list[str] = []
        with tempfile.TemporaryDirectory() as folder:
            root = _write(folder, {"docs/README.md": "# Docs\n"})
            repository = read(root, lambda name, _: asked.append(name))
        self.assertEqual((repository, asked), (Repository(root), []))

    def test_a_store_whose_package_cannot_be_loaded_is_marked_unchecked(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = _write(folder, {"docs/backlog/backlog.toml": "[backlog]\n"})
            repository = read(root, lambda name, _: None)
        self.assertEqual(repository, Repository(root, has_backlog=True))

    def test_each_fault_of_the_package_is_read_with_its_path_and_line(self) -> None:
        fault = SimpleNamespace(path=Path("BUILD.md"), line=3, message="stale")
        module = SimpleNamespace(BacklogStore=lambda root: root, check_backlog=lambda store: [fault])
        with tempfile.TemporaryDirectory() as folder:
            root = _write(folder, {"docs/backlog/backlog.toml": "[backlog]\n"})
            repository = read(root, lambda name, _: module)
        self.assertEqual(repository.faults, (Issue(Path("BUILD.md"), 3, "stale"),))

    def test_reports_nothing_for_a_store_the_tool_wrote(self) -> None:
        """A store written by the commands checks clean, an open design no entry cites included."""
        backlog = tooling_bridge.load("backlog", Path(__file__).resolve().parents[3])
        with tempfile.TemporaryDirectory() as folder:
            root = _write(folder, {
                "docs/README.md": "# Docs\n",
                "docs/design/PHYSICS/README.md": "# Physics\n\n**Status:** Open — phase P1 to be built\n",
            })
            editor = backlog.BacklogEditor(backlog.BacklogStore(root), owner_allows=lambda _entry: True)
            editor.add_area("BUILD")
            editor.add_work(area="BUILD", priority="P1", because="blocks-work", title="Fix the gate",
                            done_when="it passes")
            repository = collect([root])[0]
            self.assertTrue(repository.has_backlog)
            self.assertEqual(list(rule_backlog(repository)), [])


if __name__ == "__main__":
    unittest.main()
