# test_nvidia_tools.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Setup fetches NVIDIA's ptxas, libdevice and cuda.h when a GPU of theirs is compiled for."""

from __future__ import annotations

import pytest

from sushicore.errors import DigestMismatchError
from sushicore.provision.nvidia_licence import K_CUDA_LICENCE
from sushicore.provision.toolchains.nvidia_tools import NvidiaTools
from sushicore.provision.toolchains.stamp import read_toolchain_stamp, write_toolchain_stamp

from tests.devices.sample_devices import GEFORCE, RADEON, shared

from .sushisycl_fakes import K_CUDART, K_NVCC, Releases, install_context

pytestmark = pytest.mark.medium

K_FILES = ("bin/ptxas", "nvvm/libdevice/libdevice.10.bc", "include/cuda.h")


def _releases(version: str = "12.9.86") -> Releases:
    """Return a server of NVIDIA's two archives."""
    return Releases().publish("cuda-nvcc", version, K_NVCC).publish("cuda-cudart", version, K_CUDART)


def _provide(home, console, releases, **options):
    """Provide the tools to a run over *home* and return their folder."""
    ctx = install_context(home, releases, **{"devices": shared(GEFORCE), **options})
    return NvidiaTools(releases.fetch).provide(ctx, console)


def test_the_three_files_are_kept_and_the_archives_are_not(tmp_path, recording_console):
    """Check the content of the folder, laid out like a CUDA toolkit, and nothing beside it."""
    root = _provide(tmp_path, recording_console, _releases())
    assert root == tmp_path / "toolchains" / "nvidia-tools"
    held = {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()}
    assert held == {*K_FILES, ".sushi_toolchain.json"}
    assert read_toolchain_stamp(root)["tag"] == "12.9.86"
    assert [path.name for path in root.parent.iterdir()] == ["nvidia-tools"]


def test_a_second_run_downloads_nothing(tmp_path, recording_console):
    """Check that files at the pinned version are kept."""
    releases = _releases()
    _provide(tmp_path, recording_console, releases)
    releases.fetched.clear()
    assert _provide(tmp_path, recording_console, releases) is not None
    assert releases.fetched == []


def test_files_of_an_older_version_are_replaced(tmp_path, recording_console):
    """Check that a new pin reaches a machine that already has the tools."""
    root = _provide(tmp_path, recording_console, _releases("12.9.9"))
    _provide(tmp_path, recording_console, _releases("12.9.86"))
    assert read_toolchain_stamp(root)["tag"] == "12.9.86"


def test_a_machine_without_a_gpu_of_nvidia_gets_nothing(tmp_path, recording_console):
    """Check that a Radeon alone starts no download and asks for no licence."""
    releases = _releases()
    ctx = install_context(tmp_path, releases, devices=shared(RADEON))
    tools = NvidiaTools(releases.fetch)
    assert (tools.licences(ctx), tools.provide(ctx, recording_console)) == ([], None)
    assert releases.fetched == []


def test_the_licence_is_asked_for_only_before_a_download(tmp_path, recording_console):
    """Check the licence of a first run and of the run after it."""
    releases = _releases()
    ctx = install_context(tmp_path, releases, devices=shared(GEFORCE))
    tools = NvidiaTools(releases.fetch)
    assert tools.licences(ctx) == [K_CUDA_LICENCE]
    tools.provide(ctx, recording_console)
    assert tools.licences(ctx) == []


def test_without_consent_nothing_is_downloaded_and_the_licence_is_named(
        tmp_path, recording_console):
    """Check that a refused licence leaves the machine without the tools and says which one."""
    releases = _releases()
    assert _provide(tmp_path, recording_console, releases, accepted=False) is None
    assert releases.fetched == []
    assert K_CUDA_LICENCE.link in recording_console.texts("error")[0]


def test_a_failed_upgrade_keeps_the_older_files(tmp_path, recording_console):
    """Check that a machine offline still compiles with what it has."""
    root = _provide(tmp_path, recording_console, _releases("12.9.9"))
    releases = _releases()
    releases.lose("cuda-cudart")
    assert _provide(tmp_path, recording_console, releases) == root
    assert read_toolchain_stamp(root)["tag"] == "12.9.9"
    assert "no route to host" in recording_console.texts("error")[0]


def test_an_archive_with_another_digest_stops_the_run(tmp_path, recording_console):
    """Check that no file of an archive that is not the pinned one is kept."""
    releases = _releases()
    releases.spoil("cuda-nvcc")
    with pytest.raises(DigestMismatchError):
        _provide(tmp_path, recording_console, releases)
    assert not (tmp_path / "toolchains" / "nvidia-tools").exists()


def test_a_dry_run_says_what_it_would_download(tmp_path, recording_console):
    """Check that a dry run writes nothing."""
    releases = _releases()
    assert _provide(tmp_path, recording_console, releases, dry_run=True) is None
    assert "ptxas" in recording_console.texts("info")[0]
    assert not (tmp_path / "toolchains").exists()


def test_a_file_that_was_deleted_is_fetched_again(tmp_path, recording_console):
    """Check that a stamp alone does not pass for the files."""
    root = tmp_path / "toolchains" / "nvidia-tools"
    root.mkdir(parents=True)
    write_toolchain_stamp(root, "NVIDIA", "12.9.86")
    _provide(tmp_path, recording_console, _releases())
    assert all((root / name).is_file() for name in K_FILES)
