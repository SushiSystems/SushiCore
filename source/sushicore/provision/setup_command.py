# setup_command.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Provisions what a module needs to build, then reports its readiness."""

from __future__ import annotations

from functools import partial
from typing import Sequence

from ..build_purpose import Purpose
from ..deps_fragment import pins_at
from ..devices import DeviceSelection
from . import home, module_plan, selection, sushi_setup
from .configure_step import ConfigureStep
from .detect_step import DetectStep
from .doctor_command import run_doctor
from .download_stages import download_stages
from .download_verifier import DownloadVerifier
from .gpu.registry import DEFAULT_REGISTRY
from .install_deps_step import InstallDepsStep
from .licence_consent import LicenceConsent
from .licence_consent_step import LicenceConsentStep
from .lock import LockTimeout, ProvisionLock
from .machine_actions import MachineActions
from .module_provision import ModuleProvision
from .outcome import K_EXIT_USAGE, Outcome, failed
from .install_context import InstallContext
from .pipeline import InstallPipeline
from .sinks import ModuleSink
from .toolchain_status import toolchain_status

#: Header written atop a module's ``config.local.toml``.
K_SINK_HEADER = [
    "# Auto-generated. Machine-specific tool paths for this module.",
    "# Safe to edit; re-running `setup` backs this up first.",
]

#: Seconds ``setup`` waits for another process's ``ProvisionLock`` before giving up.
K_LOCK_TIMEOUT = 600.0


def _detect_options(module: ModuleProvision) -> dict:
    """Return the keyword arguments of the detect step that *module* replaces."""
    options: dict = {"toolchain_status": module.seams.toolchains
                     or partial(toolchain_status, home=module.home)}
    if module.seams.sycl_compiler:
        options["sycl_compiler"] = module.seams.sycl_compiler
    return options


def run_setup(module: ModuleProvision, *, dry_run: bool, yes: bool,
              toolchains: Sequence[str], accept_licences: bool = False,
              runs_on: Purpose | None = None) -> Outcome:
    """Provisions *module*'s closure, then reports readiness, and returns how the run ended.

    Args:
        accept_licences: Whether the user accepted the run's third-party licences on the
            command line; a machine run without it installs none of them.
        runs_on: The machines the builds are for, as the command line says it; the variable and
            the config decide when None.
    """
    console = module.console()
    root = module.project_root()
    cfg = module.load_config()
    try:
        purpose = module.purpose("setup", cfg, runs_on)
    except ValueError as exc:
        console.error(str(exc))
        return failed(K_EXIT_USAGE)
    timeout = K_LOCK_TIMEOUT if module.lock_timeout is None else module.lock_timeout
    try:
        pins = pins_at(root / module_plan.fragment_of(module, root))
    except ValueError as exc:
        console.error(str(exc))
        return failed()
    fetch = InstallContext(cfg=cfg, consumer=module.profile.key,
                           program=module.profile.program, dry_run=dry_run, home=module.home)
    if not sushi_setup.prepare(fetch, root, pins, module.git_client(), timeout, console):
        return failed()
    try:
        found = module_plan.closure_for(module, root)
    except ValueError as exc:
        console.error(str(exc))
        return failed()
    if found.missing:
        for name, wanted_by in found.missing:
            console.error(module_plan.missing_module_message(name, wanted_by))
        return failed(K_EXIT_USAGE)
    source = module_plan.source_for(module, root, found)
    try:
        chosen = selection.derive(source, module_plan.presence_of(module, cfg),
                                  requested=toolchains, chosen=cfg.toolchain)
    except ValueError as exc:
        console.error(str(exc))
        return failed(K_EXIT_USAGE)
    actions = module.actions or MachineActions()
    stages = download_stages(source, console, actions)
    is_reading_devices = chosen.gpu or any(stage.reads_devices for stage in stages)
    devices = (actions.read_devices(cfg.platform, console.warn) if is_reading_devices
               else DeviceSelection(()))
    for_any_machine = chosen.gpu and purpose is Purpose.ANY_MACHINE
    if for_any_machine:
        devices = devices.also_for(DEFAULT_REGISTRY.any_machine_targets(cfg.platform))
    consent = LicenceConsent(console, accept_flag=accept_licences)
    verifier = DownloadVerifier(source.digests(cfg.platform), source.downloads(cfg.platform))
    managers = module_plan.managers_of(module, cfg, consent, verifier=verifier)
    install = InstallDepsStep(source, managers, console=console, actions=actions,
                              stages=stages, verifier=verifier)
    pipeline = InstallPipeline([
        DetectStep(source, managers, stages=stages, console=console,
                   **_detect_options(module)),
        LicenceConsentStep(consent, [install.licences]),
        install,
        ConfigureStep(ModuleSink(root / module.config_dir, K_SINK_HEADER), console=console,
                      actions=actions),
    ], console)
    ctx = InstallContext(
        cfg=cfg,
        selection=chosen,
        consumer=module.profile.key,
        program=module.profile.program,
        dry_run=dry_run,
        consent=consent,
        assume_acpp_llvm=yes,
        home=module.home,
        verifier=verifier,
        devices=devices,
        devices_command="" if for_any_machine else module.devices_command,
    )
    try:
        with ProvisionLock(home.root(home=module.home) / ".lock", timeout=timeout):
            ok = pipeline.run(ctx)
    except LockTimeout as exc:
        console.error(str(exc))
        return failed()
    refusal = consent.decision
    if refusal is not None and not refusal.granted:
        listed = [{"name": held.name, "link": held.link} for held in refusal.licences]
        return failed(refusal.code, {"licences": listed})
    if not ok:
        return failed()
    return run_doctor(module, None, managers)
