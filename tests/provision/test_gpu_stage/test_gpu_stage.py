# test_gpu_stage.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The GPU stage and the adapter build the install steps share."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from sushicore.console_memory import RecordingConsole
from sushicore.devices import (
    ChosenDevice, ChosenRule, DeviceChoice, DeviceLevel, MachineDevice, TargetArchitecture,
)
from sushicore.proc_memory import RecordingRunner
from sushicore.provision.config import ProvisionSettings
from sushicore.provision.gpu.adapter_builder_memory import InMemoryAdapterBuilder
from sushicore.provision.gpu.backend import GPUBackendSpec, ToolkitInstall
from sushicore.provision.gpu.backend_memory import InMemoryToolkitLocator
from sushicore.provision.nvidia_licence import K_CUDA_LICENCE
from sushicore.provision.gpu.registry import Registry
from sushicore.provision.licence_consent_memory import granted_consent
from sushicore.provision.packages import (
    AptManager, DnfManager, PacmanManager, ZypperManager)
from sushicore.provision.install_context import InstallContext
from sushicore.provision.toolchain_selection import ToolchainSelection
from sushicore.provision.gpu_stage import GPUStage, provision_adapters_for_run
from sushicore.provision.machine_actions import MachineActions

from tests.devices.sample_devices import ARC, GEFORCE, PROCESSOR, RADEON, shared

from .recorded_gpu_stage import RecordedGPUStage


def _actions(**overrides) -> MachineActions:
    """Build machine calls that touch nothing, with *overrides* applied."""
    return MachineActions(**{"refresh_path": lambda: None, **overrides})


def _linux_context(**overrides) -> InstallContext:
    """Build an install context for a Linux run with *overrides* applied."""
    return InstallContext(cfg=ProvisionSettings(platform="linux"),
                          **{"consent": granted_consent(K_CUDA_LICENCE), **overrides})


def _windows_context(*devices: MachineDevice, gpu: bool = True) -> InstallContext:
    """Build an install context for a Windows run on a machine whose *devices* all share work."""
    return InstallContext(cfg=ProvisionSettings(platform="windows"),
                          selection=ToolchainSelection(gpu=gpu), devices=shared(*devices),
                          consent=granted_consent(K_CUDA_LICENCE))


def _linux_gpu_context(*devices: MachineDevice, **overrides) -> InstallContext:
    """Build an install context for a Linux run that serves *devices*."""
    return _linux_context(selection=ToolchainSelection(gpu=True), devices=shared(*devices),
                          **overrides)


@pytest.mark.small
def test_provision_adapters_for_run_skips_without_a_resolved_llvm_root():
    """Check that no adapter is built, and the skip is said, when no llvm root is known."""
    built = []
    out = RecordingConsole()

    provision_adapters_for_run(
        _linux_context(), console=out, actions=_actions(resolve_config=lambda cfg, home=None: {}),
        build_adapters=lambda *args, **options: built.append(args))

    assert built == []
    assert any("GPU adapter build skipped" in text for text in out.texts("info"))


@pytest.mark.small
def test_provision_adapters_for_run_uses_the_resolved_llvm_root():
    """Check that the adapters are built against the llvm root the install resolved."""
    built = []
    ctx = _linux_context()
    ctx.resolved_paths["llvm_root"] = "/opt/llvm"

    provision_adapters_for_run(
        ctx, console=RecordingConsole(),
        actions=_actions(resolve_config=lambda cfg, home=None: {}),
        build_adapters=lambda cfg, registry, root, builder, dry_run, console: built.append(root))

    assert built == [Path("/opt/llvm")]


@pytest.mark.small
def test_provision_adapters_for_run_uses_a_toolchain_already_on_the_machine():
    """Check that a run which installed no toolchain builds against the probed llvm root."""
    built = []

    provision_adapters_for_run(
        _linux_context(), console=RecordingConsole(),
        actions=_actions(resolve_config=lambda cfg, home=None: {"llvm_root": "/usr/lib/llvm"}),
        build_adapters=lambda cfg, registry, root, builder, dry_run, console: built.append(root))

    assert built == [Path("/usr/lib/llvm")]


@pytest.mark.small
def test_provision_adapters_for_run_drops_probed_keys_the_settings_do_not_hold():
    """Check that a probed key with no field on the settings does not stop the adapter build."""
    built = []
    probed = {"llvm_root": "/opt/llvm", "cxx": "clang++", "not_a_setting": "x"}

    provision_adapters_for_run(
        _linux_context(), console=RecordingConsole(),
        actions=_actions(resolve_config=lambda cfg, home=None: probed),
        build_adapters=lambda cfg, registry, root, builder, dry_run, console: built.append(cfg.cxx))

    assert built == ["clang++"]


@pytest.mark.small
def test_provision_adapters_for_run_hands_the_builder_it_made_to_the_build():
    """Check that the build receives the builder made from the probed configuration."""
    builder = InMemoryAdapterBuilder()
    received = []
    ctx = _linux_context()
    ctx.resolved_paths["llvm_root"] = "/opt/llvm"

    provision_adapters_for_run(
        ctx, console=RecordingConsole(),
        actions=_actions(resolve_config=lambda cfg, home=None: {}),
        make_builder=lambda cfg, console: builder,
        build_adapters=lambda cfg, registry, root, made, dry_run, console: received.append(made))

    assert received == [builder]


@pytest.mark.small
def test_the_windows_gpu_stage_installs_the_toolkit_and_builds_the_adapters():
    """Check that a card gets its toolkit and then its adapter on Windows."""
    recorded = RecordedGPUStage()
    ctx = _windows_context(GEFORCE)

    recorded.stage().provision_windows(ctx)

    assert (recorded.toolkits, recorded.adapters) == (["nvidia"], [ctx])


@pytest.mark.small
def test_the_linux_gpu_stage_installs_the_toolkit_and_builds_the_adapters(recording_console):
    """Check that a card gets its toolkit and then its adapter through apt."""
    recorded = RecordedGPUStage()
    ctx = _linux_gpu_context(GEFORCE)

    recorded.stage().provision_linux(ctx, AptManager(console=recording_console))

    assert (recorded.toolkits, recorded.adapters) == (["nvidia"], [ctx])


@pytest.mark.small
@pytest.mark.parametrize("ctx", [
    _windows_context(GEFORCE, gpu=False), _windows_context(PROCESSOR), _windows_context(),
], ids=["the run serves no gpu", "a processor alone", "an empty machine"])
def test_the_gpu_stage_does_nothing_without_a_gpu_to_serve(ctx, recording_console):
    """Check that neither platform installs a toolkit or builds an adapter."""
    recorded = RecordedGPUStage()

    recorded.stage().provision_windows(ctx)
    recorded.stage().provision_linux(ctx, AptManager(console=recording_console))

    assert (recorded.toolkits, recorded.adapters) == ([], [])


@pytest.mark.small
def test_a_card_at_off_gets_no_toolkit_and_no_adapter():
    """Check that the second maker of a machine is left out once its card is off."""
    recorded = RecordedGPUStage()
    ctx = _windows_context(GEFORCE, RADEON)
    ctx.devices = ChosenRule(DeviceChoice((ChosenDevice(RADEON, DeviceLevel.OFF),))).select(
        (GEFORCE, RADEON))

    recorded.stage().provision_windows(ctx)

    assert (recorded.toolkits, recorded.adapter_makers) == (["nvidia"], ["nvidia"])


@pytest.mark.small
def test_a_maker_whose_tools_the_toolchain_brings_gets_no_toolkit():
    """Check that SushiSYCL on a machine with two makers' GPUs asks for AMD's toolkit alone."""
    recorded = RecordedGPUStage()
    ctx = _windows_context(GEFORCE, RADEON)
    ctx.selection = ToolchainSelection(gpu=True, own_tools=frozenset({"nvidia"}))

    stage = recorded.stage()
    stage.provision_windows(ctx)

    assert recorded.toolkits == ["amd"]


@pytest.mark.small
def test_a_toolchain_that_loads_no_adapter_gets_none_built():
    """Check that the toolkits are installed and the adapter build is left out."""
    recorded = RecordedGPUStage()
    ctx = _windows_context(GEFORCE)
    ctx.selection = ToolchainSelection(gpu=True, adapters=False)

    recorded.stage().provision_windows(ctx)

    assert (recorded.toolkits, recorded.adapters) == (["nvidia"], [])


@pytest.mark.small
def test_an_architecture_without_a_card_gets_the_toolkit_of_its_maker():
    """Check that a machine can be set up to compile for a card it does not have."""
    recorded = RecordedGPUStage()
    ctx = _windows_context(PROCESSOR)
    ctx.devices = replace(ctx.devices, targets=(TargetArchitecture("amd", "gfx1200"),))

    recorded.stage().provision_windows(ctx)

    assert recorded.toolkits == ["amd"]


@pytest.mark.small
def test_a_toolkit_is_chosen_for_the_architectures_of_its_maker():
    """Check that the locator of each backend learns what its kernels are compiled for."""
    locator = InMemoryToolkitLocator()
    spec = GPUBackendSpec("rocm", "amd", locator, "", lambda install: {}, "", ())
    stage = GPUStage(console=RecordingConsole(), actions=_actions(), registry=Registry((spec,)),
                     provision_adapters=lambda ctx, chosen: None)

    stage.provision_windows(_windows_context(GEFORCE, RADEON))

    assert locator.architectures == [("gfx1200",)]


@pytest.mark.small
def test_the_gpu_stage_declares_the_licence_of_every_toolkit_it_installs():
    """Check that CUDA's licence is asked for whichever maker comes first."""
    ctx = _windows_context(RADEON, GEFORCE)

    assert RecordedGPUStage().stage().toolkit_licences(ctx) == [K_CUDA_LICENCE]


@pytest.mark.small
@pytest.mark.parametrize(("ctx", "present"), [
    (_windows_context(GEFORCE, gpu=False), False), (_windows_context(RADEON), False),
    (_windows_context(), False), (_windows_context(GEFORCE), True),
], ids=["gpu not selected", "another maker", "no gpu", "toolkit already installed"])
def test_the_gpu_stage_declares_no_licence_when_it_installs_no_toolkit(ctx, present):
    """Check that a run the stage installs no CUDA toolkit for declares no licence."""
    assert RecordedGPUStage(toolkit_present=present).stage().toolkit_licences(ctx) == []


@pytest.mark.small
@pytest.mark.parametrize(("is_fitting", "asked"), [(True, []), (False, [K_CUDA_LICENCE])])
def test_the_licence_is_asked_for_a_toolkit_that_replaces_an_unfit_one(is_fitting, asked):
    """Check that a toolkit that is here and does not serve the card is no consent to a new one."""
    install = ToolkitInstall(Path("/opt/cuda"), None)
    spec = GPUBackendSpec("cuda", "nvidia", InMemoryToolkitLocator(install, is_fitting=is_fitting),
                          "", lambda found: {}, "", (), licence=K_CUDA_LICENCE)
    stage = GPUStage(console=RecordingConsole(), actions=_actions(), registry=Registry((spec,)),
                     provision_adapters=lambda ctx, chosen: None)

    assert stage.toolkit_licences(_windows_context(GEFORCE)) == asked


@pytest.mark.small
def test_a_toolkit_without_consent_is_left_out_and_the_others_are_installed(recording_console):
    """Check that CUDA is not installed behind the user's back, on either platform."""
    windows, linux = RecordedGPUStage(), RecordedGPUStage()
    refused = _windows_context(GEFORCE, RADEON)
    refused.consent = None

    windows.stage().provision_windows(refused)
    linux.stage().provision_linux(_linux_gpu_context(GEFORCE, RADEON, consent=None),
                                  AptManager(console=recording_console))

    assert (windows.toolkits, linux.toolkits) == (["amd"], ["amd"])
    assert ["nvidia" in warning for warning in refused.warnings] == [True]


@pytest.mark.small
@pytest.mark.parametrize("manager_class", [AptManager, DnfManager, PacmanManager, ZypperManager])
def test_the_linux_gpu_stage_installs_the_toolkit_on_every_distribution(
        manager_class, recording_console):
    """Check that the package manager does not decide whether an AMD card gets its toolkit."""
    recorded = RecordedGPUStage()
    ctx = _linux_gpu_context(RADEON)

    recorded.stage().provision_linux(ctx, manager_class(console=recording_console))

    assert (recorded.toolkits, recorded.adapters) == (["amd"], [ctx])


@pytest.mark.small
@pytest.mark.parametrize(("exit_code", "toolkits"), [(0, ["intel"]), (100, [])],
                         ids=["installed", "unknown to the distribution"])
def test_the_linux_gpu_stage_installs_the_driver_packages_of_the_maker(
        exit_code, toolkits, recording_console):
    """Check that an Intel GPU gets its driver from the distribution, each package once."""
    runner = RecordingRunner(recording_console).script(exit_code)
    recorded = RecordedGPUStage()
    ctx = _linux_gpu_context(ARC)

    recorded.stage().provision_linux(ctx, PacmanManager(runner, console=recording_console))

    assert runner.commands[-1].argv[-2:] == ("level-zero-loader", "intel-compute-runtime")
    assert recorded.toolkits == toolkits
    assert bool(ctx.warnings) is not bool(toolkits)
