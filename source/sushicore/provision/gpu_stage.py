# gpu_stage.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The GPU stage of an install run: the compute SDK, then the adapter builds."""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Callable, final

from .default_console import console_or_default
from .gpu.adapter_builder import AdapterBuilder, SubprocessBuildStepExecutor
from .gpu.backend import GPUBackendSpec
from .gpu.provisioning import provision_gpu_adapters
from .gpu.registry import DEFAULT_REGISTRY, Registry
from .adapter_provisioner import AdapterProvisioner
from .config import ProvisionConfig
from .dependency_home import DEFAULT_HOME, DependencyHome
from .gpu_machine import GPUMachine
from .licence_consent import Licence, is_accepted
from .package_lists import dedup
from .packages import LinuxPackageManager
from .install_context import InstallContext
from .provision_console import ProvisionConsole


def _subprocess_builder(cfg: ProvisionConfig, console: ProvisionConsole, *,
                        home: DependencyHome = DEFAULT_HOME) -> AdapterBuilder:
    """Return the adapter builder that runs its commands as processes printing through *console*.

    Args:
        home: The home whose dependency tree holds the build's work root.
    """
    return AdapterBuilder(cfg=cfg, runner=SubprocessBuildStepExecutor(console), console=console,
                          home=home)


def provision_adapters_for_run(
        ctx: InstallContext, *, console: ProvisionConsole | None = None,
        actions: GPUMachine,
        make_builder: Callable[[ProvisionConfig, ProvisionConsole], AdapterBuilder] | None = None,
        build_adapters: AdapterProvisioner | None = None,
        registry: Registry = DEFAULT_REGISTRY) -> None:
    """Build every located GPU backend's Unified Runtime adapter for this run.

    Args:
        console: The console the skip message is printed through.
        actions: The machine calls the run reads.
        make_builder: Builds the adapter builder from the probed configuration and the console;
            the subprocess builder over the home of *ctx* when ``None``.
        build_adapters: Builds the adapters of one toolchain; defaults to
            :func:`sushicore.provision.gpu.provisioning.provision_gpu_adapters`.
        registry: The GPU backends the adapters are built for; the deprecated default registry
            when omitted.
    """
    console = console_or_default(console, "provision_adapters_for_run")
    build_adapters = build_adapters or provision_gpu_adapters
    make_builder = make_builder or (
        lambda cfg, out: _subprocess_builder(cfg, out, home=ctx.home))
    actions.refresh_path()
    probed = actions.resolve_config(ctx.cfg, home=ctx.home)
    llvm_root = ctx.resolved_paths.get("llvm_root") or probed.get("llvm_root")
    if not llvm_root:
        console.info("No intel/llvm toolchain installed; GPU adapter build skipped.")
        return
    held = {field.name for field in dataclasses.fields(ctx.cfg)}
    cfg = dataclasses.replace(ctx.cfg, **{key: value for key, value in probed.items() if key in held})
    build_adapters(cfg, registry, Path(llvm_root), make_builder(cfg, console), ctx.dry_run,
                   console=console)


def _toolkit_present(ctx: InstallContext, spec: GPUBackendSpec) -> bool:
    """Return whether this machine holds a toolkit of *spec* that serves the run's GPUs."""
    wanted = ctx.devices.architectures(spec.probe_vendor)
    return spec.locator.locate_for(ctx.cfg, wanted) is not None


@final
class GPUStage:
    """The GPU part of an install run: the toolkit of each maker kernels are compiled for, then
    the adapter builds.

    Args:
        console: The console the warnings are printed through.
        actions: The machine calls the stage reads.
        install_toolkit: Installs the toolkit of a backend; the backend's own locator when omitted.
        provision_adapters: Builds the adapters of the backends it is given for a run;
            :func:`provision_adapters_for_run` when omitted.
        toolkit_present: Whether the machine holds a toolkit of a backend that serves the run.
        registry: The GPU backends the stage installs and builds for; the deprecated default
            registry when omitted.
    """

    def __init__(self, *, console: ProvisionConsole | None = None, actions: GPUMachine,
                 install_toolkit: Callable[[InstallContext, GPUBackendSpec], bool] | None = None,
                 provision_adapters: Callable[[InstallContext, Registry], None] | None = None,
                 toolkit_present: Callable[[InstallContext, GPUBackendSpec], bool] | None = None,
                 registry: Registry = DEFAULT_REGISTRY) -> None:
        """Wire the console, the machine calls and the GPU actions."""
        self._console = console_or_default(console, "GPUStage")
        self._registry = registry
        self._toolkit_present = toolkit_present or _toolkit_present
        self._install_toolkit = install_toolkit or (
            lambda ctx, spec: spec.locator.provision(
                ctx.cfg, ctx.dry_run, self._console,
                ctx.devices.architectures(spec.probe_vendor)))
        self._provision_adapters = provision_adapters or (
            lambda ctx, chosen: provision_adapters_for_run(
                ctx, console=self._console, actions=actions, registry=chosen))

    def toolkit_licences(self, ctx: InstallContext) -> list[Licence]:
        """Returns the licences the toolkits this stage installs for *ctx* need; empty when none."""
        needed = (self._missing_licence(ctx, spec) for spec in self._chosen(ctx).all())
        return [licence for licence in needed if licence is not None]

    def provision_linux(self, ctx: InstallContext, manager: LinuxPackageManager) -> None:
        """Install each maker's driver packages and toolkit, then build the adapters."""
        self._provision(ctx, lambda spec: self._install_packages(ctx, spec, manager)
                        and self._install(ctx, spec))

    def provision_windows(self, ctx: InstallContext) -> None:
        """Install the toolkit of each maker, then build the adapters."""
        self._provision(ctx, lambda spec: self._install(ctx, spec))

    def _chosen(self, ctx: InstallContext) -> Registry:
        """Return the backends of the makers whose GPUs this run sets the machine up for.

        A maker whose tools every toolchain of the run brings itself is left out.
        """
        makers = ctx.devices.makers() if ctx.gpu else ()
        return self._registry.for_makers(
            tuple(maker for maker in makers if maker not in ctx.selection.own_tools))

    def _provision(self, ctx: InstallContext, install: Callable[[GPUBackendSpec], bool]) -> None:
        """Hand each chosen backend to *install*, and build the adapters a toolchain loads."""
        if not ctx.gpu:
            return
        if not ctx.devices.makers():
            self._console.info("No GPU to compile kernels for; the processor runs them.")
            return
        chosen = self._chosen(ctx)
        for spec in chosen.all():
            if not install(spec):
                message = (f"The toolkit for the GPUs of '{spec.probe_vendor}' was not installed, "
                           "so no kernel is compiled for them. The lines above say why.")
                self._console.error(message)
                ctx.warnings.append(message)
        if ctx.selection.adapters and chosen.all():
            self._provision_adapters(ctx, chosen)

    def _install_packages(self, ctx: InstallContext, spec: GPUBackendSpec,
                          manager: LinuxPackageManager) -> bool:
        """Install the packages the driver of *spec* needs from the distribution."""
        packages = dedup(manager.translate_apt(list(spec.linux_packages)))
        if not packages or manager.install(packages, ctx.dry_run):
            return True
        self._console.warn(f"{manager.name} did not install {', '.join(packages)}, the driver "
                           f"packages for '{spec.probe_vendor}'; this distribution may not carry "
                           "them.")
        return False

    def _missing_licence(self, ctx: InstallContext, spec: GPUBackendSpec) -> Licence | None:
        """Return the licence the toolkit of *spec* needs; None when it is there or needs none."""
        if spec.licence is None or self._toolkit_present(ctx, spec):
            return None
        return spec.licence

    def _install(self, ctx: InstallContext, spec: GPUBackendSpec) -> bool:
        """Install the toolkit of *spec*, unless the user did not consent to its licence."""
        licence = None if ctx.dry_run else self._missing_licence(ctx, spec)
        if licence is not None and not is_accepted(ctx.consent, licence):
            self._console.error(f"The GPU toolkit for '{spec.probe_vendor}' needs consent to "
                                f"{licence.name}: {licence.link}")
            return False
        return self._install_toolkit(ctx, spec)
