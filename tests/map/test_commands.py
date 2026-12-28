# test_commands.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the `map` command group a Sushi command line mounts."""

from __future__ import annotations

from pathlib import Path

import pytest
import typer
from typer.testing import CliRunner

from sushicore.map.commands import create_map_app, register_map_command

from .command_sample import run_map
from .sample_repository import two_tier_sample


@pytest.mark.small
@pytest.mark.parametrize("arguments", [
    ("who", "nope"), ("deps", "nope"), ("why", "nope", "core"), ("detach", "nope"),
    ("brief", "nope"), ("problems", "nope"),
])
def test_an_unknown_module_ends_the_command_with_status_one(arguments):
    """Prints the name that was not found and exits with 1."""
    code, text = run_map(*arguments)
    assert code == 1 and "no module is called `nope`" in text


@pytest.mark.small
@pytest.mark.parametrize("name", ["who", "deps", "why", "detach", "brief", "problems"])
def test_every_subcommand_gives_an_example_that_starts_with_its_own_command(name):
    """A mounting command line's help test reads the epilog as the command's example."""
    app = create_map_app(program="sx", project_root=lambda: Path("sample"))
    command = typer.main.get_command(app).commands[name]
    assert command.epilog is not None and command.epilog.startswith(f"sx map {name}")


@pytest.mark.medium
def test_register_mounts_the_group_under_map_and_reads_the_disk(tmp_path):
    """Adds `map` to a command line, over the files of the root folder."""
    for relative, text in two_tier_sample().items():
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    lines: list[str] = []
    app = typer.Typer()
    app.command("other")(lambda: None)
    register_map_command(
        app, program="sx", panel="Code", project_root=lambda: tmp_path, report=lines.append
    )
    result = CliRunner().invoke(app, ["map", "who", "scene"])
    assert result.exit_code == 0 and lines[0].startswith("1 modules depend on scene")
