# toolchain_command.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Registers ``toolchain``: which SYCL toolchain a module and the libraries below it build with."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Mapping, Optional, Sequence

from .command_function import command_function
from .command_parameter import CommandParameter
from .panels import K_ENVIRONMENT_PANEL
from .toolchain_service import ToolchainRequest, ToolchainService
from .verbs import K_TOOLCHAIN

if TYPE_CHECKING:
    import typer

K_TOOLCHAIN_SUMMARY = "Choose the SYCL toolchain of this module and of the libraries it builds."


def _name_argument(names: Sequence[str]) -> CommandParameter:
    """Return the optional ``NAME`` argument, whose help lists *names*."""
    import typer

    return CommandParameter("name", Optional[str], typer.Argument(
        None, metavar="NAME", help=f"{' | '.join(names)}. Omit it to list them."))


def register_toolchain_command(
    app: "typer.Typer", service: ToolchainService, *, program: str, names: Sequence[str],
    panel: str = K_ENVIRONMENT_PANEL, parameters: Sequence[CommandParameter] = (),
    examples: Sequence[str] = (),
) -> None:
    """Add ``toolchain`` to *app*: ``NAME``.

    Args:
        app: The CLI's Typer application.
        service: Lists and chooses the toolchain.
        program: The CLI's command, such as ``sb``, which the examples are written with.
        names: The toolchains the help lists.
        panel: The help panel the command is listed under.
        parameters: Options of the CLI's own, listed after the shared ones and handed over as ``extra``.
        examples: Example lines of the CLI's own, listed after the shared ones.
    """
    def act(ctx: Any, values: Mapping[str, Any], extra: Mapping[str, object]) -> int:
        """Builds the request from the parsed values and hands it to the service."""
        return service.toolchain(ToolchainRequest(name=values["name"], extra=extra, obj=ctx.obj))

    epilog = "\n".join((
        f"{program} toolchain  # List them, with the chosen one marked",
        f"{program} toolchain <name>  # Choose one for every later build",
        *examples,
    ))
    app.command(K_TOOLCHAIN, rich_help_panel=panel, epilog=epilog)(
        command_function((_name_argument(names),), parameters, act, K_TOOLCHAIN_SUMMARY))
