# commands.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Registers the ``setup``, ``doctor``, ``link`` and ``unlink`` commands every module CLI shares.

Each command body lives in its own module; this one declares their options and ends every command
with one ``result`` event.
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import partial
from pathlib import Path
from typing import Any, Callable, Optional

from ..build_purpose import Purpose, runs_on_option
from ..command_surface.command_function import command_function
from ..command_surface.command_parameter import CommandParameter
from .doctor import GROUPS
from .doctor_command import run_doctor
from .link_command import run_link, run_unlink
from .module_provision import ModuleProvision
from .outcome import K_EXIT_USAGE, finish
from .setup_command import run_setup
from .toolchains.registry import DEFAULT_REGISTRY

__all__ = ["ModuleProvision", "register_provision_commands"]

#: The help text of ``setup``.
K_SETUP_SUMMARY = "Provision what this module needs to build, then report readiness."


def _setup_parameters(module: ModuleProvision) -> tuple[CommandParameter, ...]:
    """Return the options of ``setup``; ``--runs-on`` is one only where *module* has that build."""
    import typer

    shared = (
        CommandParameter("dry_run", bool, typer.Option(False, "--dry-run", help="Show, don't change.")),
        CommandParameter("yes", bool, typer.Option(
            False, "--yes", "-y",
            help="Assume yes on the LLVM-download prompt, for unattended runs.")),
        CommandParameter("toolchain", Optional[list[str]], typer.Option(
            None, "--toolchain", help="Also install this toolchain: "
                                      + " | ".join(DEFAULT_REGISTRY.names()) + ". Repeatable.")),
        CommandParameter("accept_licences", bool, typer.Option(
            False, "--accept-licences",
            help="Accept the third-party licences setup names, for unattended runs.")),
    )
    if module.purpose_switch is None:
        return shared
    return (*shared, CommandParameter("runs_on", Optional[Purpose], runs_on_option("setup")))


def _setup(module: ModuleProvision, ctx: Any, values: Mapping[str, Any],
           extra: Mapping[str, object]) -> int:
    """Provision *module* as the options say, and return the exit code."""
    del ctx, extra
    return finish(module.console(), run_setup(
        module, dry_run=values["dry_run"], yes=values["yes"], toolchains=values["toolchain"] or (),
        accept_licences=values["accept_licences"], runs_on=values.get("runs_on")))


def register_provision_commands(app: "typer.Typer", module: ModuleProvision) -> None:
    """Add the four provision commands to *app*, or ``doctor`` alone to a binary install."""
    import typer

    program = module.profile.program

    def command(name: str, *examples: str) -> Callable[[Callable[..., None]], Callable[..., None]]:
        """Return the decorator registering *name* under the module's panel with *examples*."""
        epilog = "\n".join(f"{program} {example}" for example in (name, *examples))
        return app.command(name, rich_help_panel=module.panel, epilog=epilog)

    binary = module.is_binary()

    if not binary:
        command("setup", "setup --dry-run  # Show what would be installed",
                "setup --toolchain adaptivecpp  # Also install a second SYCL toolchain")(
            command_function(_setup_parameters(module), (), partial(_setup, module), K_SETUP_SUMMARY))

    known_groups = (*GROUPS, *(name for name in module.groups if name not in GROUPS))

    @command("doctor", "doctor --for build  # Only the checks a build needs")
    def doctor(
        for_group: Optional[str] = typer.Option(
            None, "--for", help="Restrict the report to one check group: " + " | ".join(known_groups) + "."),
    ) -> None:
        """Report on this machine's readiness to build the module."""
        console = module.console()
        if for_group is not None and for_group not in known_groups:
            console.error(
                f"Unknown check group '{for_group}'; choose one of: {', '.join(known_groups)}.")
            raise typer.Exit(K_EXIT_USAGE)
        groups = {for_group} if for_group else None
        raise typer.Exit(finish(console, run_doctor(module, groups)))

    if binary:
        return

    @command("link", "link --workspace ~/sushi  # Name the workspace instead of finding it")
    def link(
        workspace: Optional[Path] = typer.Option(
            None, "--workspace", help="Workspace root to register this module in."),
    ) -> None:
        """Record this module's location in a workspace's module registry."""
        raise typer.Exit(finish(module.console(), run_link(module, workspace)))

    @command("unlink")
    def unlink(
        workspace: Optional[Path] = typer.Option(
            None, "--workspace", help="Workspace root to remove this module from."),
    ) -> None:
        """Remove this module's entry from a workspace's module registry."""
        raise typer.Exit(finish(module.console(), run_unlink(module, workspace)))
