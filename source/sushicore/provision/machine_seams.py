# machine_seams.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The three builders a module CLI replaces to make provisioning read a machine it does not run on."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable, Optional, final

from .config import ProvisionConfig
from .check import Check

if TYPE_CHECKING:
    from .dependency_home import DependencyHome
    from .packages import IPackageManager


@final
@dataclass(frozen=True, slots=True)
class MachineSeams:
    """What a module hands the shared commands in place of the real machine reads.

    Args:
        managers: Builds the package managers a configuration provisions through.
        base_checks: Builds the stock checks ``doctor`` opens with.
        toolchains: Reads ``(name, present, detail)`` of each SYCL toolchain off the machine.
        sycl_compiler: Reads ``(label, location)`` of the SYCL compiler a build would use.

    Each is None to use the platform's own.
    """

    managers: Optional[Callable[[ProvisionConfig], "list[IPackageManager]"]] = None
    base_checks: Optional[Callable[[ProvisionConfig, str], list[Check]]] = None
    toolchains: Optional[Callable[[ProvisionConfig, bool], list[tuple[str, bool, str]]]] = None
    sycl_compiler: Optional[
        Callable[[ProvisionConfig, "DependencyHome | None"], tuple[str | None, str]]] = None
