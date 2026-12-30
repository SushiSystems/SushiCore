# test_nvidia_tools_stage.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""A module that compiles SushiSYCL's kernels itself gets NVIDIA's tools from its own pin."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pytest

from sushicore.provision.config import ProvisionSettings
from sushicore.provision.fragments import SHARED_OWNER, Dependency
from sushicore.provision.fragments_memory import InMemoryDependencySource
from sushicore.provision.nvidia_licence import K_CUDA_LICENCE
from sushicore.provision.nvidia_tools_stage import NvidiaToolsStage
from sushicore.provision.toolchains.nvidia_tools import NvidiaTools

from tests.devices.sample_devices import GEFORCE, RADEON, shared

from .toolchains.sushisycl_fakes import K_CUDART, K_NVCC, Releases, install_context

pytestmark = pytest.mark.medium


@dataclass
class ModuleSettings(ProvisionSettings):
    """The settings of a module that can name the tools."""

    nvidia_tools: str = ""


def _releases() -> Releases:
    """Return a server of NVIDIA's two archives."""
    return (Releases().publish("cuda-nvcc", "12.9.86", K_NVCC)
            .publish("cuda-cudart", "12.9.79", K_CUDART))


def _stage(releases: Releases, console, owner: str = "sushisycl") -> NvidiaToolsStage:
    """Return the stage of a module whose fragments pin the archives under *owner*."""
    source = InMemoryDependencySource([Dependency(name=name, owner=owner)
                                       for name in ("cuda-nvcc", "cuda-cudart")])
    return NvidiaToolsStage(source, console, NvidiaTools(releases.fetch))


def _context(home: Path, releases: Releases, device=GEFORCE, nvidia_tools: str = ""):
    """Return a Linux run on a machine with *device*, with the module's setting."""
    ctx = install_context(home, releases, devices=shared(device))
    ctx.cfg = ModuleSettings(platform="linux", nvidia_tools=nvidia_tools)
    return ctx


def test_the_tools_are_fetched_after_the_licence_and_once(tmp_path, recording_console):
    """Check the first run and the one after it."""
    releases = _releases()
    stage, ctx = _stage(releases, recording_console), _context(tmp_path, releases)
    asked, rows = stage.licences(ctx), stage.rows(ctx)
    stage.provision(ctx)
    assert (asked, [row[:3] for row in rows]) == ([K_CUDA_LICENCE], [
        ("cuda-nvcc", "MISSING", "sushisycl"), ("cuda-cudart", "MISSING", "sushisycl")])
    assert (tmp_path / "toolchains/nvidia-tools/bin/ptxas").is_file()
    assert (stage.licences(ctx), stage.rows(ctx)[0][1]) == ([], "OK")


@pytest.mark.parametrize(("device", "named", "status"), [
    (RADEON, "", "NOT NEEDED"), (GEFORCE, "/opt/cuda", "OK"),
], ids=["no GPU of NVIDIA", "a toolkit a person named"])
def test_nothing_is_fetched_when_the_tools_are_not_due(
        tmp_path, recording_console, device, named, status):
    """Check that neither a licence nor a download comes up, and that the inventory says why."""
    releases = _releases()
    stage = _stage(releases, recording_console)
    ctx = _context(tmp_path, releases, device, named)
    stage.provision(ctx)
    assert (stage.licences(ctx), stage.rows(ctx)[0][1], releases.fetched) == ([], status, [])


def test_the_shared_pin_alone_starts_nothing(tmp_path, recording_console):
    """Check that a module on another toolchain never meets the stage."""
    releases = _releases()
    stage = _stage(releases, recording_console, SHARED_OWNER)
    ctx = _context(tmp_path, releases)
    stage.provision(ctx)
    assert (stage.reads_devices, stage.rows(ctx), stage.licences(ctx)) == (False, [], [])
    assert releases.fetched == []


def test_a_setting_that_names_the_fetched_folder_keeps_it_current(tmp_path, recording_console):
    """Check that naming setup's own folder does not stop its upgrades."""
    releases = _releases()
    named = str(tmp_path / "toolchains" / "nvidia-tools")
    ctx = _context(tmp_path, releases, nvidia_tools=named)
    assert _stage(releases, recording_console).licences(ctx) == [K_CUDA_LICENCE]
