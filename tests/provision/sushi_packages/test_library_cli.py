# test_library_cli.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for the finder of a library's own command line."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from sushicore.provision.sushi_packages.library_cli import CheckoutCliFinder, MemoryCliFinder
from sushicore.provision.sushi_packages.package_error import PackageError

pytestmark = pytest.mark.medium


def _declare(checkout: Path, text: str) -> None:
    """Write *text* as the project file of the CLI in *checkout*."""
    (checkout / "cli").mkdir()
    (checkout / "cli" / "pyproject.toml").write_text(text, encoding="utf-8")


def test_a_command_is_imported_from_the_checkout(tmp_path):
    """Check the folder Python imports the CLI from."""
    _declare(tmp_path, '[project.scripts]\nsl = "somelog.app:main"\n')
    assert CheckoutCliFinder().find(tmp_path, "sl").source == tmp_path / "cli"


def test_a_command_keeps_its_name_and_exit_code(tmp_path):
    """Check that the entry point sees the command's name and that its result is the exit code."""
    _declare(tmp_path, '[project.scripts]\nsl = "somelog:App.start"\n')
    (tmp_path / "cli" / "somelog.py").write_text(
        "import sys\n\n\nclass App:\n    @staticmethod\n    def start():\n"
        "        return 7 if sys.argv == ['sl', 'build'] else 1\n", encoding="utf-8")
    cli = CheckoutCliFinder().find(tmp_path, "sl")
    result = subprocess.run([*cli.command, "build"], env={"PYTHONPATH": str(cli.source)},
                            check=False, timeout=9)
    assert result.returncode == 7


@pytest.mark.parametrize("text", [
    "", "[project.scripts]\n", '[project.scripts]\nsl = "somelog"\n',
    '[project.scripts]\nsl = "somelog:main()"\n',
])
def test_a_command_the_checkout_does_not_declare_is_refused(tmp_path, text):
    """Check that a missing or unusable entry point is refused by the command's name."""
    _declare(tmp_path, text)
    with pytest.raises(PackageError, match="declares no command 'sl'"):
        CheckoutCliFinder().find(tmp_path, "sl")


def test_a_checkout_without_a_cli_is_refused(tmp_path):
    """Check that a missing project file is refused by its path."""
    with pytest.raises(PackageError, match="pyproject.toml"):
        CheckoutCliFinder().find(tmp_path, "sl")


def test_a_project_file_that_is_no_toml_is_refused(tmp_path):
    """Check that a broken project file raises the error of the packages."""
    _declare(tmp_path, "[project")
    with pytest.raises(PackageError, match="cannot read"):
        CheckoutCliFinder().find(tmp_path, "sl")


def test_the_memory_finder_answers_from_its_table():
    """Check the answers for a command in the table and for one beside it."""
    finder = MemoryCliFinder({"sl": ("python", "sl.py")})
    assert finder.find(Path("log"), "sl").command == ("python", "sl.py")
    assert finder.find(Path("log"), "sr").command == ("sr",)
