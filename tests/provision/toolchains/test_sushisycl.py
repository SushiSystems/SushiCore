# test_sushisycl.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Setup installs SushiSYCL with its compiler and its NVIDIA tools, and names them to it."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.nvidia_licence import K_CUDA_LICENCE
from sushicore.provision.toolchains.driver_settings import read_driver_setting
from sushicore.provision.toolchains.front_end_bundle import FrontEndBundle
from sushicore.provision.toolchains.nvidia_tools import NvidiaTools
from sushicore.provision.toolchains.sushisycl import SushiSYCLToolchain
from sushicore.provision.toolchains.sushisycl_package import SushiSYCLPackage

from tests.devices.sample_devices import GEFORCE, RADEON, shared

from .sushisycl_fakes import (
    K_CUDART, K_NVCC, K_PACKAGE, K_SETTINGS, Releases, install_context, plant_clang, plant_package,
    toolchain_env)

pytestmark = pytest.mark.medium


def _releases() -> Releases:
    """Return a server of SushiSYCL and of NVIDIA's two archives."""
    return (Releases().publish("sushisycl", "v0.1.0", K_PACKAGE)
            .publish("cuda-nvcc", "12.9.86", K_NVCC).publish("cuda-cudart", "12.9.79", K_CUDART))


def _toolchain(releases: Releases, clang_major: int = 23) -> SushiSYCLToolchain:
    """Return the installer over *releases* and a clang of *clang_major*."""
    return SushiSYCLToolchain(
        package=SushiSYCLPackage(releases.fetch), nvidia=NvidiaTools(releases.fetch),
        front_end=FrontEndBundle(clang_major=lambda _path: clang_major))


def _install(home: Path, console, device=GEFORCE, *, clang_major: int = 23, **options):
    """Install SushiSYCL on a machine with *device* and a bundle; return the run and its result."""
    llvm = plant_clang(home / "llvm")
    ctx = install_context(home, _releases(), devices=shared(device),
                          **{"llvm_root": str(llvm), **options})
    return ctx, _toolchain(_releases(), clang_major).install(ctx, toolchain_env(console))


def _setting(home: Path, name: str) -> str:
    """Return a setting of the package installed below *home*."""
    return read_driver_setting(home / "toolchains" / "sushisycl", name)


def test_a_machine_with_an_nvidia_gpu_gets_everything_and_the_compiler_knows_it(
        tmp_path, recording_console):
    """Check the recorded package and the two paths its settings name."""
    ctx, ok = _install(tmp_path, recording_console)
    assert ok
    assert ctx.resolved_paths["sushisycl_root"] == str(tmp_path / "toolchains" / "sushisycl")
    assert Path(_setting(tmp_path, "front_end")) == tmp_path / "llvm" / "bin" / "clang++"
    assert Path(_setting(tmp_path, "nvidia_tools")) == tmp_path / "toolchains" / "nvidia-tools"


def test_a_machine_without_one_gets_no_file_of_nvidia(tmp_path, recording_console):
    """Check that the setting stays empty, which the compiler reads as 'not installed'."""
    _, ok = _install(tmp_path, recording_console, RADEON)
    assert ok
    assert _setting(tmp_path, "nvidia_tools") == ""


def test_a_refused_licence_leaves_a_toolchain_for_the_processor(tmp_path, recording_console):
    """Check that the package is installed and the run warns of the missing tools."""
    ctx, ok = _install(tmp_path, recording_console, accepted=False)
    assert ok
    assert _setting(tmp_path, "nvidia_tools") == ""
    assert len(ctx.warnings) == 1


def test_a_toolkit_a_person_named_is_kept_and_no_licence_is_asked_for(tmp_path, recording_console):
    """Check that a set ``nvidia_tools`` skips the download."""
    plant_package(tmp_path / "toolchains" / "sushisycl",
                  K_SETTINGS.replace("nvidia_tools = ''", "nvidia_tools = '/cuda'"))
    ctx, ok = _install(tmp_path, recording_console)
    assert ok
    assert _setting(tmp_path, "nvidia_tools") == "/cuda"
    assert _toolchain(_releases()).licences(ctx) == []
    assert not (tmp_path / "toolchains" / "nvidia-tools").exists()


def test_the_licence_of_nvidia_is_asked_for_only_when_sushisycl_is_installed(tmp_path):
    """Check a run that installs it and one that installs another toolchain."""
    toolchain = _toolchain(_releases())
    ctx = install_context(tmp_path, _releases(), devices=shared(GEFORCE))
    assert toolchain.licences(ctx) == [K_CUDA_LICENCE]
    ctx.selection = type(ctx.selection)(frozenset({"intel-llvm"}))
    assert toolchain.licences(ctx) == []


def test_no_licence_is_asked_for_a_package_a_person_named(tmp_path):
    """Check that setup asks for no consent to a download it does not start."""
    named = plant_package(tmp_path / "mine")
    ctx = install_context(tmp_path, _releases(), devices=shared(GEFORCE), sushisycl_root=str(named))
    assert _toolchain(_releases()).licences(ctx) == []


def test_settings_that_lack_the_tools_fail_the_install_and_not_the_licence_step(
        tmp_path, recording_console):
    """Check that a damaged settings file is one error of the install, naming the setting."""
    plant_package(tmp_path / "toolchains" / "sushisycl", "front_end = ''\n")
    ctx, ok = _install(tmp_path, recording_console)
    assert _toolchain(_releases()).licences(ctx) == []
    assert not ok
    assert "nvidia_tools" in recording_console.texts("error")[-1]


def test_a_package_a_person_named_is_recorded_and_not_written(tmp_path, recording_console):
    """Check that the settings file of a build of their own keeps its content."""
    named = plant_package(tmp_path / "mine")
    ctx, ok = _install(tmp_path, recording_console, sushisycl_root=str(named))
    assert ok
    assert Path(ctx.resolved_paths["sushisycl_root"]).samefile(named)
    assert (named / "bin/sushisycl.toml").read_text(encoding="utf-8") == K_SETTINGS


def test_a_clang_that_is_too_old_fails_the_install(tmp_path, recording_console):
    """Check that a toolchain that cannot compile a kernel does not pass for installed."""
    ctx, ok = _install(tmp_path, recording_console, clang_major=21)
    assert not ok
    assert "sushisycl_root" not in ctx.resolved_paths


def test_a_dry_run_writes_nothing(tmp_path, recording_console):
    """Check that it succeeds and leaves no folder of toolchains."""
    _, ok = _install(tmp_path, recording_console, dry_run=True)
    assert ok
    assert not (tmp_path / "toolchains").exists()
