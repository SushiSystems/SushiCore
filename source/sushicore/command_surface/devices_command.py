# devices_command.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Registers ``devices``: what each device of this machine is installed, built and used for."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Mapping, Optional, Sequence

from ..devices.device_setting import K_AUTO, K_SETTINGS
from .command_function import command_function
from .command_parameter import CommandParameter
from .devices_service import DevicesRequest, DevicesService
from .panels import K_ENVIRONMENT_PANEL
from .verbs import K_DEVICES

if TYPE_CHECKING:
    import typer

K_DEVICES_SUMMARY = "Choose what each GPU and the processor of this machine are used for."


def _parameters() -> tuple[CommandParameter, ...]:
    """Return the two arguments and the option every CLI has."""
    import typer

    return (
        CommandParameter("name", Optional[str], typer.Argument(
            None, metavar="NAME", help="A maker, 'integrated', 'cpu', an architecture or a part of "
                                       "the name. Omit it to list the devices.")),
        CommandParameter("setting", Optional[str], typer.Argument(
            None, metavar="SETTING", help=(
                f"{' | '.join(K_SETTINGS)}. '{K_AUTO}' forgets the choice."))),
        CommandParameter("choose", bool, typer.Option(
            False, "--choose", help="Set every device in one view of the terminal.")),
    )


def register_devices_command(
    app: "typer.Typer", service: DevicesService, *, program: str,
    panel: str = K_ENVIRONMENT_PANEL, parameters: Sequence[CommandParameter] = (),
    examples: Sequence[str] = (),
) -> None:
    """Add ``devices`` to *app*: ``NAME SETTING``, ``--choose``.

    Args:
        app: The CLI's Typer application.
        service: Lists and chooses the devices.
        program: The CLI's command, such as ``sb``, which the examples are written with.
        panel: The help panel the command is listed under.
        parameters: Options of the CLI's own, listed after the shared ones and handed over as ``extra``.
        examples: Example lines of the CLI's own, listed after the shared ones.
    """
    def act(ctx: Any, values: Mapping[str, Any], extra: Mapping[str, object]) -> int:
        """Builds the request from the parsed values and hands it to the service."""
        return service.devices(DevicesRequest(
            name=values["name"], setting=values["setting"], choose=values["choose"], extra=extra,
            obj=ctx.obj))

    epilog = "\n".join((
        f"{program} devices  # List them with their levels",
        f"{program} devices 3080 main  # Work that names no device goes to this card",
        f"{program} devices integrated share  # Add the GPU inside the processor",
        f"{program} devices gfx1200 build  # Compile for a card this machine does not have",
        f"{program} devices auto  # Forget every choice",
        *examples,
    ))
    app.command(K_DEVICES, rich_help_panel=panel, epilog=epilog)(
        command_function(_parameters(), parameters, act, K_DEVICES_SUMMARY))
