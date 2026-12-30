# package_command.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Registers the shared ``package`` command of a CLI whose repository makes a library others link."""

from __future__ import annotations

from collections.abc import Callable

from ..proc import CommandRunner
from .config import ProvisionConfig
from .module_provision import ModuleProvision
from .packed_tree import plain_name
from .packing_command import PackingVerb, register_packing_command

#: Packs the Release tree, since the projects that link a library take an optimised one.
K_PACKAGE = PackingVerb(
    name="package",
    summary="Install the built library to a prefix and archive it for the projects that link it.",
    build_type="Release",
)


def register_package_command(app: "typer.Typer", module: ModuleProvision,
                             runner: CommandRunner | None = None,
                             tree_name: Callable[[ProvisionConfig], str] = plain_name,
                             compiler: Callable[[ProvisionConfig], str] | None = None) -> None:
    """Add ``package`` to *app*, which packs the library of its repository.

    Args:
        app: The CLI's Typer application.
        module: What the CLI hands the shared commands; its config names the cmake executable,
            and its switch gives the command ``--runs-on``.
        runner: Runs cmake and CPack; a runner that exits 127 for a missing executable when ``None``.
        tree_name: Deprecated: the former name of the tree, for a CLI that gives no *compiler*.
        compiler: Returns the word the name of the tree that is packed starts with when
            ``--build-dir`` names none: the SYCL toolchain, or the word of the compiler.
    """
    register_packing_command(app, module, K_PACKAGE, runner, tree_name, compiler)
