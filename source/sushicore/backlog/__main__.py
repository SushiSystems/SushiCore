# __main__.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Runs the `backlog` group for a repository that has no CLI of its own.

Usage: python -m sushicore.backlog [--root DIR] <command> ...
"""

from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from ..command_groups import K_BACKLOG
from ..errors import SushiCoreError
from ..renderer import force_utf8
from .commands import register_backlog_commands

if TYPE_CHECKING:
    import click
    import typer

K_PROGRAM = "python -m sushicore.backlog"
K_EXIT_FAILURE = 1


def command_line(argv: Sequence[str]) -> tuple[Path, list[str]]:
    """Returns the repository named by --root, or the current folder, and the arguments the group reads."""
    arguments = list(argv)
    root = Path.cwd()
    if len(arguments) >= 2 and arguments[0] == "--root":
        root = Path(arguments[1])
        arguments = arguments[2:]
    return root, arguments


def build_app(root: Path) -> "typer.Typer":
    """Returns the application that holds the group, its examples printed in this module's form."""
    import typer

    app = typer.Typer(name=K_PROGRAM, no_args_is_help=True, add_completion=False)
    register_backlog_commands(
        app, program=K_PROGRAM, panel="Documentation", project_root=lambda: root.resolve(),
        invocation=K_PROGRAM)
    return app


def build_command(root: Path) -> "click.Command":
    """Returns the group itself, so its usage line and its examples name no group of its own."""
    import typer

    return typer.main.get_command(build_app(root)).commands[K_BACKLOG]


def main(argv: Sequence[str] | None = None) -> int:
    """Runs one command of the group on the repository at --root, or the current folder."""
    import typer

    force_utf8((sys.stdout, sys.stderr))

    root, arguments = command_line(sys.argv[1:] if argv is None else argv)
    try:
        code = build_command(root).main(arguments, prog_name=K_PROGRAM, standalone_mode=False)
    except SushiCoreError as error:
        print(f"{K_PROGRAM}: {error}", file=sys.stderr)
        return K_EXIT_FAILURE
    except typer.Exit as stop:
        return stop.exit_code
    except Exception as error:
        if not (hasattr(error, "show") and hasattr(error, "exit_code")):
            raise
        error.show()
        return error.exit_code
    return code if isinstance(code, int) else 0


if __name__ == "__main__":
    sys.exit(main())
