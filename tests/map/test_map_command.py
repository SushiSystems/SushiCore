# test_map_command.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that a command from outside the package joins the `map` group."""

from __future__ import annotations

from pathlib import Path

import pytest
import typer
from typer.testing import CliRunner

from sushicore.map.commands import create_map_app


pytestmark = pytest.mark.small


class _PingCommand:
    """Answers `ping` with how the group is started."""

    def add_to(self, app: typer.Typer, session, say: str) -> None:
        """Declares `ping` on *app*, beside a second command that keeps it a group."""
        app.command("ping")(lambda: session.report(say))
        app.command("other")(lambda: None)


def test_the_group_holds_the_commands_it_is_given():
    """Declares a command from outside, and none of its own beside it."""
    lines: list[str] = []
    app = create_map_app(
        program="sx", project_root=lambda: Path("sample"), report=lines.append,
        commands=(_PingCommand(),),
    )
    assert CliRunner().invoke(app, ["ping"]).exit_code == 0 and lines == ["sx map"]
    assert CliRunner().invoke(app, ["who", "core"]).exit_code != 0
