# test_records_commands.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that one call adds every group of the Records panel to a CLI."""

from pathlib import Path

import pytest
import typer
from typer.testing import CliRunner

from sushicore.command_groups import K_GROUPS
from sushicore.command_surface import register_records_commands

pytestmark = pytest.mark.small


def _app() -> typer.Typer:
    app = typer.Typer()

    @app.callback()
    def root() -> None:
        """Root."""

    register_records_commands(app, program="sx", project_root=lambda: Path("."))
    return app


def test_the_three_groups_are_listed_under_the_records_panel():
    groups = [(group.name, group.rich_help_panel) for group in _app().registered_groups]
    assert groups == [("backlog", "Records"), ("design", "Records"), ("map", "Records")]


@pytest.mark.parametrize("group, verb", [("backlog", "list"), ("design", "owner"), ("map", "who")])
def test_each_group_writes_its_examples_with_the_program(group: str, verb: str):
    result = CliRunner().invoke(_app(), [group, verb, "--help"], env={"COLUMNS": "200"})
    assert f"sx {group} {verb}" in result.output


def test_the_registered_groups_are_the_ones_the_package_names():
    assert tuple(group.name for group in _app().registered_groups) == K_GROUPS


def test_a_caller_replaces_the_registrars():
    seen = []

    def registrar(app, *, program, panel, project_root, report, group_cls):
        seen.append((program, panel))

    register_records_commands(typer.Typer(), program="sx", project_root=lambda: Path("."),
                              registrars=(registrar,))

    assert seen == [("sx", "Records")]
