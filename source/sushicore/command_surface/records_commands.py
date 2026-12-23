# records_commands.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Registers every group of the Records panel: the backlog, the design topics and the map."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from sushicore.backlog import register_backlog_commands
from sushicore.design import register_design_commands
from sushicore.map import register_map_command

from .panels import K_RECORDS_PANEL

if TYPE_CHECKING:
    import typer

class RecordsRegistrar(Protocol):
    """Adds one group of the Records panel to a CLI."""

    def __call__(
        self, app: "typer.Typer", *, program: str, panel: str, project_root: Callable[[], Path],
        report: Callable[[str], None], group_cls: type | None,
    ) -> None:
        """Adds the group to *app* under *panel*."""


#: The registrar of each group of the Records panel, in the order the help page lists them.
K_RECORDS_GROUPS: tuple[RecordsRegistrar, ...] = (
    register_backlog_commands, register_design_commands, register_map_command)


def register_records_commands(
    app: "typer.Typer",
    *,
    program: str,
    project_root: Callable[[], Path],
    report: Callable[[str], None] = print,
    group_cls: type | None = None,
    registrars: Sequence[RecordsRegistrar] = K_RECORDS_GROUPS,
) -> None:
    """Adds every group of the Records panel to *app*.

    Args:
        app: The CLI's Typer application.
        program: The CLI's command, such as ``sd``, which the examples are written with.
        project_root: Returns the repository root; called when a command runs.
        report: Prints one line of a result the way the CLI prints.
        group_cls: The click group class of the CLI's help pages.
        registrars: Adds each group; a caller replaces one to give it other dependencies.
    """
    for register in registrars:
        register(app, program=program, panel=K_RECORDS_PANEL, project_root=project_root,
                 report=report, group_cls=group_cls)
