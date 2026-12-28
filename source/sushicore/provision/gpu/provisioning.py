# provisioning.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Wiring every registered GPU backend's adapter build into one install run."""

from __future__ import annotations

import typing
from pathlib import Path

from ..default_console import console_or_default
from ..target import target_of
from ..toolchains.compiler_identity import read_intel_llvm_commit
from .toolkit_vendor import ToolkitSourceError

if typing.TYPE_CHECKING:
    from ..config import ProvisionConfig
    from .adapter_builder import AdapterBuilder
    from .backend import ToolkitInstall
    from .registry import Registry
    from .toolchain_part import ToolchainPart


def _clang_path(toolchain_root: Path, cfg: "ProvisionConfig") -> Path:
    """Return the compiler binary whose commit identifies the installed bundle."""
    return toolchain_root / "bin" / target_of(cfg).clang_executable


def provision_gpu_adapters(
    cfg: "ProvisionConfig",
    registry: "Registry",
    toolchain_root: Path,
    builder: "AdapterBuilder",
    dry_run: bool,
    commit_reader: typing.Callable[[Path], str | None] = read_intel_llvm_commit,
    *,
    console: typing.Any = None,
) -> None:
    """Fit one toolchain for every located backend: its adapter and the parts its kernels need.

    Args:
        dry_run: Report the action without touching the filesystem.
        console: The console the run reports through.
    """
    console = console_or_default(console, "provision_gpu_adapters")
    try:
        _provision(cfg, registry, toolchain_root, builder, dry_run, commit_reader, console)
    except Exception as exc:
        console.warn(f"GPU adapter provisioning failed ({type(exc).__name__}): {exc}")


def _provision(
    cfg: "ProvisionConfig",
    registry: "Registry",
    toolchain_root: Path,
    builder: "AdapterBuilder",
    dry_run: bool,
    commit_reader: typing.Callable[[Path], str | None],
    console: typing.Any,
) -> None:
    """Run the provisioning steps proper, with recoverable errors left to the caller."""
    commit = commit_reader(_clang_path(toolchain_root, cfg))
    if commit is None:
        if dry_run:
            console.info("(dry-run) would read the compiler commit and build GPU adapters.")
        else:
            console.warn(
                "Could not read the intel/llvm commit the installed SYCL toolchain "
                "was built from; skipping every GPU adapter build.")
        return

    for spec in registry.all():
        install: "ToolkitInstall | None" = spec.locator.locate(cfg)
        if install is None:
            console.info(f"{spec.vendor} toolkit not found; adapter build skipped.")
            continue
        builder.build(spec, install, toolchain_root, commit, dry_run)
        for part in spec.toolchain_parts:
            _provide_part(part, toolchain_root, dry_run, console)


def _provide_part(part: "ToolchainPart", toolchain_root: Path, dry_run: bool,
                  console: typing.Any) -> None:
    """Install *part* unless the toolchain holds it, and say what happened."""
    if part.is_installed(toolchain_root):
        console.info(f"{part.name} already in the compiler's folder.")
        return
    if dry_run:
        console.info(f"(dry-run) would install the {part.name} into the compiler's folder.")
        return
    try:
        part.install(toolchain_root)
    except (ToolkitSourceError, OSError) as error:
        console.warn(f"{part.name} not installed: {error}. No kernel compiles for these cards "
                     "until setup installs them.")
        return
    console.success(f"{part.name} installed into the compiler's folder.")
