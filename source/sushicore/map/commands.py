# commands.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Declares the `map` command group a Sushi command line mounts."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from ..app_window import AppWindow, Window
from ..command_groups import K_MAP
from .change_history import ChangeHistory, GitChangeHistory
from .map_command import MapCommand
from .map_session import MapSession
from .repository_files import DiskRepositoryFiles, RepositoryFiles
from .subcommands.brief import BriefCommand
from .subcommands.deps import DepsCommand
from .subcommands.detach import DetachCommand
from .subcommands.problems import ProblemsCommand
from .subcommands.who import WhoCommand
from .subcommands.why import WhyCommand
from .subcommands.window import WindowCommand

if TYPE_CHECKING:
    import typer


#: Every command of the group, in the order the help lists them.
K_COMMANDS: tuple[MapCommand, ...] = (
    WindowCommand(), WhoCommand(), DepsCommand(), WhyCommand(), DetachCommand(), BriefCommand(),
    ProblemsCommand(),
)


def create_map_app(
    *,
    program: str,
    project_root: Callable[[], Path],
    report: Callable[[str], None] = print,
    group_cls: type | None = None,
    window: Window | None = None,
    files: Callable[[Path], RepositoryFiles] = DiskRepositoryFiles,
    history: Callable[[Path], ChangeHistory] = GitChangeHistory,
    invocation: str | None = None,
    commands: Sequence[MapCommand] = K_COMMANDS,
) -> "typer.Typer":
    """Returns the `map` application: the window by default, and one subcommand per question.

    Args:
        program: The name of the command line, used in the examples of the help.
        project_root: Returns the repository root; called when a command runs.
        report: Prints one line of the result the way the CLI prints.
        group_cls: The click group class the CLI draws its help with, or None for typer's own.
        window: What shows the page; a browser app window by default.
        files: Returns what reads the repository at a root; the working tree on disk by default.
        history: Returns what tells which files changed together; git by default.
        invocation: The command line an example starts with; `<program> map` when None.
        commands: The commands of the group; every one there is by default.
    """
    import typer

    say = invocation or f"{program} map"
    options = {} if group_cls is None else {"cls": group_cls}
    app = typer.Typer(
        help=f"Show who depends on whom. `{say}` alone opens the dependency graph in a window.",
        invoke_without_command=True,
        add_completion=False,
        **options,
    )

    session = MapSession(project_root, report, window or AppWindow(), files, history)
    for command in commands:
        command.add_to(app, session, say)
    return app


def register_map_command(
    app: "typer.Typer",
    *,
    program: str,
    panel: str,
    project_root: Callable[[], Path],
    report: Callable[[str], None] = print,
    group_cls: type | None = None,
) -> None:
    """Adds the `map` group to *app* under *panel*; the arguments are those of `create_map_app`."""
    group = create_map_app(
        program=program, project_root=project_root, report=report, group_cls=group_cls
    )
    app.add_typer(group, name=K_MAP, rich_help_panel=panel)
