# module_plan.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Works out what a module needs: its package managers, its fragments and its dependency source."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from .default_console import console_or_default
from ..deps_fragment import pins_at
from . import closure as closure_module
from . import manifests, sushi_setup
from .closure import Closure
from .config import ProvisionConfig
from .dependency_home import DEFAULT_HOME, DependencyHome
from .download_checking import DownloadChecking
from .fragments import TomlDependencySource
from .licence_consent import LicenceConsent
from .module_manifest import fragment_path
from .module_provision import ModuleProvision
from .manager_plan import MANAGER_PLANS
from .packages import IPackageManager
from .target import target_of
from .toolchain_status import toolchain_presence


def managers_for(cfg: ProvisionConfig, console: Any = None,
                 consent: LicenceConsent | None = None, *,
                 home: DependencyHome = DEFAULT_HOME,
                 verifier: DownloadChecking | None = None) -> list[IPackageManager]:
    """Returns the package managers this platform provisions dependencies through.

    Args:
        console: The console the managers print through.
        consent: The run's licence consent; winget installs only what it covers.
        home: The home whose root the managers use; the deprecated default home when omitted.
        verifier: Checks the managers' downloads; the deprecated default slot's when ``None``.
    """
    console = console_or_default(console, "managers_for")
    plan = MANAGER_PLANS.plan_for(target_of(cfg), home=home, verifier=verifier)
    return plan.managers(cfg, consent, console)


def managers_of(module: ModuleProvision, cfg: ProvisionConfig,
                consent: LicenceConsent | None = None, *,
                verifier: DownloadChecking | None = None) -> list[IPackageManager]:
    """Returns the package managers of *module*: the ones it names, else the platform's.

    Args:
        consent: The run's licence consent, handed to the platform's managers.
        verifier: Checks the platform managers' downloads; the deprecated default slot's when ``None``.
    """
    if module.seams.managers:
        return module.seams.managers(cfg)
    return managers_for(cfg, module.console(), consent, home=module.home, verifier=verifier)


def presence_of(module: ModuleProvision, cfg: ProvisionConfig) -> dict[str, bool]:
    """Returns each SYCL toolchain mapped to whether *module*'s machine has it."""
    if module.seams.toolchains:
        return {name: present for name, present, _text in module.seams.toolchains(cfg, False)}
    return toolchain_presence(cfg, home=module.home)


def fragment_of(module: ModuleProvision, root: Path,
                declared: Callable[[Path], str] = fragment_path) -> str:
    """Returns the dependency fragment of *module*: the one it names, else the one its manifest declares.

    Args:
        declared: Reads the fragment the manifest at a root declares.
    """
    return module.fragment or declared(root)


def closure_for(module: ModuleProvision, root: Path) -> Closure:
    """Returns the fragments *module* needs: the base when asked for, its modules', its own.

    Raises:
        ValueError: The modules depend on one another in a cycle, or a fragment is malformed.
    """
    shared = [(manifests.base_fragment(), manifests.BASE_OWNER)] if module.uses_base else []
    locate = sushi_setup.locator(module.locate, root, pins_at(root / fragment_of(module, root)))
    return closure_module.resolve(module.profile.key, root, locate,
                                  fragment=fragment_of(module, root), shared=shared)


def source_for(module: ModuleProvision, root: Path, found: Closure) -> TomlDependencySource:
    """Returns the dependency source over *found*, or over the module's own fragment path."""
    sources = list(found.sources) or [(root / fragment_of(module, root), module.profile.key)]
    return TomlDependencySource(sources, console=module.console())


def missing_module_message(module: str, wanted_by: str) -> str:
    """Returns the line that tells a user where the checkout of *module* belongs."""
    return (f"{wanted_by} builds on {module}, and no checkout of it was found. "
            f"Clone it beside this repository or set {module.upper()}_DIR.")
