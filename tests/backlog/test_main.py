# test_main.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests `python -m sushicore.backlog`, the group for a repository with no CLI of its own."""

from __future__ import annotations

import io
import shlex
import sys

import click
import pytest
from click.testing import CliRunner

from sushicore.backlog import BacklogEditor
from sushicore.backlog.__main__ import K_PROGRAM, build_command, command_line, main

pytestmark = pytest.mark.medium


def test_main_runs_a_command_on_the_root_it_is_given(store, capsys):
    """`--root` names the repository; the exit code is the command's."""
    assert main(["--root", str(store.root), "area", "list"]) == 0
    assert capsys.readouterr().out.split() == ["BUILD", "PHYSICS"]


def test_main_prints_a_backlog_error_as_one_line(store, capsys):
    """A refused change exits 1 with one line on standard error."""
    code = main(["--root", str(store.root), "show", "B-1"])
    assert code == 1
    assert capsys.readouterr().err.strip() == "python -m sushicore.backlog: B-1 names no open entry"


def test_main_shows_an_arrow_on_a_cp1252_console_without_raising(store, monkeypatch):
    """A title with an arrow reaches a console that cannot hold it without a UnicodeEncodeError."""
    entry = BacklogEditor(store, owner_allows=lambda _entry: True).add_work(
        area="PHYSICS", priority="P2", title="Step → solve", done_when="it passes")
    console = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", console)
    assert main(["--root", str(store.root), "show", entry.ident]) == 0


def _examples(command: click.Command) -> list[str]:
    """Returns every line of every epilog below *command*, the examples `--help` prints."""
    found = [line for line in (command.epilog or "").splitlines() if line.strip()]
    for child in getattr(command, "commands", {}).values():
        found += _examples(child)
    return found


def test_every_printed_example_runs_as_printed_in_module_form(store):
    """Each example starts with the module form and names a command the group holds."""
    group = build_command(store.root)
    examples = _examples(group)
    assert len(examples) > 20
    for example in examples:
        assert example.startswith(f"{K_PROGRAM} "), example
        _, arguments = command_line(shlex.split(example[len(K_PROGRAM):]) + ["--help"])
        result = CliRunner().invoke(group, arguments, prog_name=K_PROGRAM)
        assert "No such command" not in result.output, example
        assert result.exit_code == 0, (example, result.output)


def test_the_usage_line_names_the_command_in_module_form(store):
    """The usage `--help` prints runs as printed: the module, then the command, with no group between."""
    result = CliRunner().invoke(build_command(store.root), ["next", "--help"], prog_name=K_PROGRAM)
    assert f"Usage: {K_PROGRAM} next [OPTIONS]" in click.unstyle(result.output)
