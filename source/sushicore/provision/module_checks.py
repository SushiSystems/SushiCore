# module_checks.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Assembles the rows ``doctor`` runs for a source checkout of a module."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional, Sequence, final

from sushicore.deps_fragment import Fragment

from . import home
from .dependency_home import DependencyHome
from .checks import (
    capability_check,
    chosen_toolchain_check,
    digest_check,
    fragment_check,
    modules_check,
    stamp_check,
    standard_checks,
)
from .config import ProvisionConfig
from .dependency_presence import held_by_managers
from .check import Check
from .fragments import IDependencySource
from .git_client import IGitClient
from .git_trust_check import git_trust_check
from .opencl_processors import OpenClProcessor, read_opencl_processors
from .packages import IPackageManager
from .processor_check import processor_check
from .sushi_source_check import pin_conflict_check, sushi_source_check, unpinned_check
from .toolchain_status import toolchain_presence


@final
@dataclass(frozen=True)
class ModuleState:
    """What the doctor rows of one module read.

    Args:
        owner: The module's lower-case name.
        program: The command a user types, such as ``sr``.
        own: The module's own fragment, or None when it has none.
        missing: Each module with no checkout and the module that wanted it.
    """

    cfg: ProvisionConfig
    root: Path
    owner: str
    program: str
    own: Optional[Fragment]
    source: IDependencySource
    missing: Sequence[tuple[str, str]]


def _sushi_checks(state: ModuleState, git: IGitClient, fix: str) -> list[Check]:
    """Return one row per pinned or unpinned Sushi library, and the pin conflict row."""
    if state.own is None:
        return []
    pins = state.own.pins
    pinned = {pin.name for pin in pins}
    rows: list[Check] = [sushi_source_check(state.root, pin, git, fix) for pin in pins]
    rows += [unpinned_check(state.root, name) for name in state.own.depends_on
             if name not in pinned]
    if pins:
        rows.append(pin_conflict_check(state.owner, state.root, pins))
    return rows


def doctor_checks(state: ModuleState, managers: list[IPackageManager], git: IGitClient,
                  base_checks: Optional[Callable[[ProvisionConfig, str], list[Check]]] = None,
                  presence: Optional[dict[str, bool]] = None,
                  dependency_home: DependencyHome | None = None,
                  read_processors: Callable[[], tuple[OpenClProcessor, ...]] = (
                      read_opencl_processors),
                  ) -> list[Check]:
    """Return every check ``doctor`` runs for *state*'s module, before its own extra checks.

    Args:
        base_checks: Builds the stock checks the rows open with; the standard ones when None.
        presence: Each toolchain mapped to whether the machine has it; probed when None.
        dependency_home: The home whose root the stamp is read from; the default home when None.
        read_processors: Lists the processors the machine's OpenCL drivers report.
    """
    cfg = state.cfg
    fix = f"{state.program} setup"
    clone = "clone it beside this repository"
    held = presence if presence is not None else toolchain_presence(cfg)
    return ((base_checks or standard_checks)(cfg, fix)
            + [git_trust_check(state.root, git),
               modules_check(state.missing, clone),
               capability_check(state.source, held, fix),
               chosen_toolchain_check(state.source, held, cfg.toolchain, state.program),
               fragment_check(state.source, cfg.platform, False, fix,
                              held_by_managers(managers, cfg.platform)),
               processor_check(state.source, cfg.platform, dependency_home, fix, read_processors,
                               cfg.toolchain),
               stamp_check(home.root(home=dependency_home)),
               digest_check(state.source, cfg.platform)]
            + _sushi_checks(state, git, fix))
