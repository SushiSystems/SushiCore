# test_runs_on_option.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""``--runs-on`` takes the two purposes and tells what holds without it."""

from __future__ import annotations

from typing import Optional

import pytest
import typer
from typer.testing import CliRunner

from sushicore.build_purpose import Purpose, runs_on_option

pytestmark = pytest.mark.small


def _run(*arguments: str):
    """Runs a command that prints the purpose it was given."""
    app = typer.Typer()

    @app.command()
    def build(runs_on: Optional[Purpose] = runs_on_option("build")) -> None:
        """Prints the parsed value."""
        typer.echo(repr(runs_on))

    return CliRunner().invoke(app, list(arguments))


def test_the_option_is_none_when_it_is_not_given():
    assert _run().output.strip() == "None"


@pytest.mark.parametrize("purpose", list(Purpose))
def test_the_option_takes_each_purpose(purpose):
    assert _run("--runs-on", purpose.value).output.strip() == repr(purpose)


def test_the_option_refuses_another_word():
    assert _run("--runs-on", "everywhere").exit_code == 2


@pytest.mark.parametrize(("command", "default"), [
    ("build", "else this-machine."), ("package", "else any-machine.")])
def test_the_help_names_the_default_of_the_command(command, default):
    assert runs_on_option(command).help.endswith(default)
