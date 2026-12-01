# test_main.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests `python -m sushicore.design`, the group for a repository with no CLI of its own."""

from __future__ import annotations

import io
import shlex
import sys

import click
import pytest
from click.testing import CliRunner

from sushicore.design.__main__ import K_PROGRAM, build_command, main

pytestmark = pytest.mark.medium


def test_main_opens_a_topic_and_returns_0(store):
    """The group runs on --root and returns the command's code."""
    arguments = ["--root", str(store.root), "new", "ATMOSPHERE", "--modules", "modules/atmosphere", "--about", "The air."]
    assert main(arguments) == 0


def test_main_checks_a_topic_as_clean(store, capsys):
    """A topic the tool wrote passes `check`, which says so on standard output."""
    store.create("ATMOSPHERE", modules=["modules/atmosphere"], about="The air.")
    assert main(["--root", str(store.root), "check"]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "clean"


def test_main_prints_a_design_error_as_one_line(store, capsys):
    """An unknown topic exits 1 with one line on standard error."""
    assert main(["--root", str(store.root), "show", "RAIN"]) == 1
    assert capsys.readouterr().err.strip() == "python -m sushicore.design: 'RAIN' is not a design topic"


def test_main_shows_an_arrow_on_a_cp1252_console_without_raising(store, monkeypatch):
    """A console that cannot hold an arrow gets the glyph written, not a UnicodeEncodeError."""
    store.create("ATMOSPHERE", modules=["modules/atmosphere"], about="Air \u2192 rain.")
    console = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", console)
    assert main(["--root", str(store.root), "show", "ATMOSPHERE"]) == 0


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
    assert len(examples) >= 10
    for example in examples:
        assert example.startswith(f"{K_PROGRAM} "), example
        result = CliRunner().invoke(group, [*shlex.split(example[len(K_PROGRAM):]), "--help"], prog_name=K_PROGRAM)
        assert "No such command" not in result.output, example
        assert result.exit_code == 0, (example, result.output)


def test_the_usage_line_names_the_command_in_module_form(store):
    """The usage `--help` prints runs as printed: the module, then the command, with no group between."""
    result = CliRunner().invoke(build_command(store.root), ["list", "--help"], prog_name=K_PROGRAM)
    assert f"Usage: {K_PROGRAM} list [OPTIONS]" in click.unstyle(result.output)
