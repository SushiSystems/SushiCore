# packing_command.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Declares the one command behind ``package`` and ``ship``: install a built tree, then archive it."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Optional, final

from ..build_purpose import Purpose, runs_on_option
from ..command_surface.command_function import command_function
from ..command_surface.command_parameter import CommandParameter
from ..proc import CommandRunner, Runner
from .config import ProvisionConfig
from .module_provision import ModuleProvision
from .package_install import PackageInstaller
from .packed_tree import PackedTree, plain_name
from .process_run import K_PROGRAM

#: Where the install goes unless told otherwise, below the checkout.
K_DEFAULT_PREFIX = "build/dist"

K_MISSING_EXIT_CODE = 127
"""The exit code the command returns when cmake or CPack is not found."""


@final
@dataclass(frozen=True, slots=True)
class PackingVerb:
    """The word a CLI packs a tree with and what the word means there.

    Args:
        name: The command, such as ``package``.
        summary: What the command does, the sentence of its help.
        build_type: The type of the tree it takes when no tree is named, such as ``Release``.
    """

    name: str
    summary: str
    build_type: str


def _parameters(verb: PackingVerb, module: ModuleProvision) -> tuple[CommandParameter, ...]:
    """Returns the options of *verb*; ``--runs-on`` is one only where *module* has a switch."""
    import typer

    shared = (
        CommandParameter("build_dir", Optional[str], typer.Option(
            None, "--build-dir",
            help=f"The built tree to install from. Defaults to the {verb.build_type} tree.")),
        CommandParameter("prefix", Optional[str], typer.Option(
            None, "--prefix",
            help=f"Where to install; the folder is emptied first. Defaults to {K_DEFAULT_PREFIX}.")),
        CommandParameter("no_archive", bool, typer.Option(
            False, "--no-archive", help="Install only; do not run CPack.")),
        CommandParameter("force", bool, typer.Option(
            False, "--force", help="Clear a --prefix that holds files this command did not stage.")),
    )
    if module.purpose_switch is None:
        return shared
    return (*shared, CommandParameter("runs_on", Optional[Purpose], runs_on_option(verb.name)))


def register_packing_command(app: "typer.Typer", module: ModuleProvision, verb: PackingVerb,
                             runner: CommandRunner | None = None,
                             tree_name: Callable[[ProvisionConfig], str] = plain_name,
                             compiler: Callable[[ProvisionConfig], str] | None = None) -> None:
    """Add *verb* to *app*: install a built tree to a prefix, then archive it with CPack.

    The command installs; it does not check what it installs.

    Args:
        app: The CLI's Typer application.
        module: What the CLI hands the shared commands; its config names the cmake executable,
            and its switch gives the command ``--runs-on``.
        runner: Runs cmake and CPack; a runner that exits 127 for a missing executable when ``None``.
        tree_name: Deprecated: the former name of the tree, for a CLI that gives no *compiler*.
        compiler: Returns the word the name of the tree that is packed starts with when
            ``--build-dir`` names none: the SYCL toolchain, or the word of the compiler.
    """
    program = module.profile.program
    tree = PackedTree(module.purpose_switch, compiler, tree_name)
    command = f"{program} {verb.name}"
    epilog = "\n".join((
        command,
        f"{command} --build-dir build/pkg-x --prefix ../staging --no-archive",
        f"{command} --prefix ../staging --force  # Clear a folder {program} did not stage",
    ))

    def pack(ctx: Any, values: Mapping[str, Any], extra: Mapping[str, object]) -> int:
        """Installs the tree the options name, or the default one, and returns the exit code."""
        del ctx, extra
        console, cfg, root = module.console(), module.load_config(), module.project_root()
        cmake = cfg.expand(cfg.cmake_exe) if cfg.cmake_exe else "cmake"
        runs = runner or Runner(console, K_PROGRAM, missing_exit_code=K_MISSING_EXIT_CODE)
        if values["build_dir"]:
            folder = Path(values["build_dir"])
            installer = PackageInstaller(console, cmake, runs)
        else:
            purpose = module.purpose(verb.name, cfg, values.get("runs_on"))
            folder = tree.folder(root, cfg, verb.build_type, purpose)
            made_by = tree.build_command(program, verb.build_type, purpose)
            installer = PackageInstaller(console, cmake, runs, f"run {made_by} first")
        return installer.install(root, folder, Path(values["prefix"] or K_DEFAULT_PREFIX),
                                 archive=not values["no_archive"], force=values["force"])

    app.command(verb.name, rich_help_panel=module.panel, epilog=epilog)(
        command_function(_parameters(verb, module), (), pack, verb.summary))
