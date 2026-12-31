# commands.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The `backlog` command group, registered on a CLI from where its repository is.

The behaviour of each command is in `docs/reference/BACKLOG.md`. Each command is registered by its
own function in `command_read.py` or `command_write.py`; this file builds the groups and the
context they share and calls them in the order `--help` lists them.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Callable

from ..command_groups import K_BACKLOG
from ..design.store import DesignStore
from . import command_read, command_write
from .command_context import CommandContext, TopicOf
from .history import GitHistory, Recorded
from .model import Entry
from .owner_dialog import ask_owner

if TYPE_CHECKING:
    import typer

K_HELP = "Read and change the backlog: one table of B-<n> entries per area, in docs/backlog/."


def register_backlog_commands(
    app: "typer.Typer",
    *,
    program: str,
    panel: str,
    project_root: Callable[[], Path],
    report: Callable[[str], None] = print,
    group_cls: type | None = None,
    history: Callable[[Path], Recorded | None] = GitHistory().read,
    invocation: str | None = None,
    topics: Callable[[Path], TopicOf] | None = None,
    owner_allows: Callable[[Entry, Path], bool] = ask_owner,
) -> None:
    """Adds the `backlog` group to *app* under *panel*, with examples that name *program*.

    Args:
        app: The application to add the group to.
        invocation: The command line an example starts with; `<program> backlog` when None.
        project_root: Returns the repository root; called when a command runs.
        report: Prints one line of the result the way the CLI prints.
        history: Returns what git recorded of the backlog, or None when git cannot read it.
        topics: Returns, for a root, what tells the design topic a path belongs to; the
            repository's design topics by default.
        owner_allows: Asks whether a P2 or P3 entry of a root may be opened, when the command
            carries no permission; a question at the terminal by default, and no without one.
    """
    import typer

    def typer_app(help_text: str) -> typer.Typer:
        """Returns a group with the CLI's help class."""
        options: dict = {"help": help_text, "no_args_is_help": True, "rich_markup_mode": "rich"}
        if group_cls is not None:
            options["cls"] = group_cls
        return typer.Typer(**options)

    context = CommandContext(
        invocation=invocation or f"{program} {K_BACKLOG}", project_root=project_root, report=report,
        history=history, topics=topics or _design_topics, owner_allows=owner_allows,
    )
    backlog_app = typer_app(K_HELP)
    add_app = typer_app("Add an entry of work, or one for a condition a reader meets.")
    area_app = typer_app("List or add the areas of the backlog.")

    command_read.register_list(backlog_app, context)
    command_read.register_show(backlog_app, context)
    command_read.register_next(backlog_app, context)
    command_read.register_here(backlog_app, context)
    command_read.register_decisions(backlog_app, context)
    command_read.register_flow(backlog_app, context)
    command_read.register_stale(backlog_app, context)
    command_write.register_add_work(add_app, context)
    command_write.register_add_issue(add_app, context)
    command_write.register_set(backlog_app, context)
    command_write.register_close(backlog_app, context)
    command_write.register_pin(backlog_app, context)
    command_write.register_unpin(backlog_app, context)
    command_write.register_area_list(area_app, context)
    command_write.register_area_add(area_app, context)
    command_write.register_move(backlog_app, context)
    command_write.register_area_merge(area_app, context)
    command_write.register_renumber(backlog_app, context)
    command_write.register_migrate(backlog_app, context)
    command_read.register_check(backlog_app, context)

    backlog_app.add_typer(add_app, name="add")
    backlog_app.add_typer(area_app, name="area")
    app.add_typer(backlog_app, name=K_BACKLOG, rich_help_panel=panel)


def _design_topics(root: Path) -> TopicOf:
    """Returns what tells the design topic a path belongs to, from the topics under *root*."""
    return DesignStore(root).resolver().topic_of
