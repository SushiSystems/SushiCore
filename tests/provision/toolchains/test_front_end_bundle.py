# test_front_end_bundle.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""SushiSYCL gets a clang++ that is new enough, and a bundle a person named is left alone."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.install_context import InstallContext
from sushicore.provision.toolchains.front_end_bundle import FrontEndBundle
from sushicore.provision.toolchains.stamp import toolchains_dir
from sushicore.provision.toolchains.toolchain import ToolchainEnv

from .invented_toolchain import InventedInstaller
from .sushisycl_fakes import install_context, plant_clang, toolchain_env

pytestmark = pytest.mark.medium


class PlantingInstaller(InventedInstaller):
    """Writes a bundle whose clang has *major* where the bundle's installer puts it."""

    def __init__(self, majors: dict[Path, int], major: int | None = 23) -> None:
        """Hold the table the version reader answers from.

        Args:
            major: The version it installs; None for a download that fails.
        """
        super().__init__("intel-llvm")
        self._majors = majors
        self._major = major
        self.refreshed: list[bool] = []

    def install(self, ctx: InstallContext, env: ToolchainEnv) -> bool:
        """Write the bundle and record it, unless it is there and no refresh was asked for."""
        self.refreshed.append(ctx.refresh_toolchains)
        root = toolchains_dir(home=ctx.home) / "llvm-sycl"
        if self._major is not None:
            plant_clang(root)
            self._majors[root / "bin" / "clang++"] = self._major
            ctx.resolved_paths["llvm_root"] = str(root)
        return True


def _bundle(majors, major: int | None = 23) -> tuple[FrontEndBundle, PlantingInstaller]:
    """Return the unit over a fake installer, with the versions of the clangs in *majors*."""
    installer = PlantingInstaller(majors, major)
    return FrontEndBundle(installer, majors.get), installer


def _own(home: Path) -> Path:
    """Return the folder the bundle's installer writes to."""
    return home / "toolchains" / "llvm-sycl"


def test_a_machine_without_a_bundle_gets_the_pinned_one(tmp_path, recording_console):
    """Check the compiler that comes back and that nothing is replaced."""
    bundle, installer = _bundle({})
    found = bundle.provide(install_context(tmp_path), toolchain_env(recording_console))
    assert found == _own(tmp_path) / "bin" / "clang++"
    assert installer.refreshed == [False]


def test_a_bundle_that_is_new_enough_is_kept(tmp_path, recording_console):
    """Check that no installer runs and that the module's settings learn the bundle."""
    clang = plant_clang(_own(tmp_path)) / "bin" / "clang++"
    bundle, installer = _bundle({clang.resolve(): 23, clang: 23})
    ctx = install_context(tmp_path)
    assert bundle.provide(ctx, toolchain_env(recording_console)) is not None
    assert installer.refreshed == []
    assert Path(ctx.resolved_paths["llvm_root"]).samefile(_own(tmp_path))


def test_an_older_bundle_of_setup_is_replaced(tmp_path, recording_console):
    """Check that a machine set up before SushiSYCL needed clang 23 is brought up to it."""
    clang = plant_clang(_own(tmp_path)) / "bin" / "clang++"
    bundle, installer = _bundle({clang.resolve(): 21, clang: 21})
    assert bundle.provide(install_context(tmp_path), toolchain_env(recording_console)) is not None
    assert installer.refreshed == [True]


def test_an_older_bundle_a_person_named_is_an_error_and_is_kept(tmp_path, recording_console):
    """Check that setup names the setting and installs nothing over a person's choice."""
    named = plant_clang(tmp_path / "mine")
    bundle, installer = _bundle({named / "bin" / "clang++": 21})
    ctx = install_context(tmp_path / "home", llvm_root=str(named))
    assert bundle.provide(ctx, toolchain_env(recording_console)) is None
    assert installer.refreshed == []
    assert "llvm_root" in recording_console.texts("error")[0]


def test_a_newer_bundle_a_person_named_is_kept_by_a_refresh(tmp_path, recording_console):
    """Check that a refresh replaces what setup installed and nothing else."""
    named = plant_clang(tmp_path / "mine")
    bundle, installer = _bundle({named / "bin" / "clang++": 24})
    ctx = install_context(tmp_path / "home", llvm_root=str(named), refresh=True)
    assert bundle.provide(ctx, toolchain_env(recording_console)) == named / "bin" / "clang++"
    assert installer.refreshed == []


@pytest.mark.parametrize("major", [None, 22], ids=["none", "too old"])
def test_a_bundle_that_cannot_be_used_is_an_error(tmp_path, recording_console, major):
    """Check that a failed download and a pin that is too old do not pass for a compiler."""
    bundle, _ = _bundle({}, major)
    assert bundle.provide(install_context(tmp_path), toolchain_env(recording_console)) is None
    assert len(recording_console.texts("error")) == 1
