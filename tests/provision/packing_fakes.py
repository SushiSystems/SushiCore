# packing_fakes.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Provides an app that carries one packing command, and the built trees it packs."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

import typer
from typer.testing import CliRunner

from sushicore.build_purpose import PurposeSwitch
from sushicore.console_memory import RecordingConsole
from sushicore.proc_memory import RecordingRunner
from sushicore.profile import ModuleProfile
from sushicore.provision.commands import ModuleProvision
from sushicore.provision.config import ProvisionSettings


def built_tree(root: Path, tree: str) -> Path:
    """Creates the configured build tree *tree* under *root* and returns its path."""
    path = root / tree
    path.mkdir(parents=True)
    (path / "CMakeCache.txt").write_text(f"CMAKE_HOME_DIRECTORY:INTERNAL={root}\n", encoding="utf-8")
    return path


@dataclass
class ShipSettings(ProvisionSettings):
    """The settings of a CLI whose project builds something else for any machine."""

    runs_on: str = ""


def run_packing(register: Callable[..., None], root: Path, arguments: Sequence[str],
                settings: ProvisionSettings | None = None,
                switch: PurposeSwitch | None = None) -> tuple[int, list[str], str]:
    """Runs *arguments* on an app *register* adds its command to.

    Args:
        settings: What the CLI loads; plain settings when None.
        switch: How the project of the CLI hears what it is built for.

    Returns:
        The exit code, the first command that ran or an empty list, and the error lines.
    """
    console = RecordingConsole()
    runner = RecordingRunner(console)
    app = typer.Typer()

    @app.callback()
    def _root():
        """Test app."""

    register(app, ModuleProvision(
        profile=ModuleProfile(name="sushilog", program="sl", env_prefix="SL",
                              root_marker="sushilog.marker"),
        project_root=lambda: root,
        load_config=lambda: settings or ProvisionSettings(platform="linux", cmake_exe="/c/cmake"),
        console=lambda: console, purpose_switch=switch), runner=runner)
    result = CliRunner().invoke(app, list(arguments))
    calls = [list(command.argv) for command in runner.commands]
    return result.exit_code, calls[0] if calls else [], "\n".join(call.text for call in console.calls if call.kind == "error")
