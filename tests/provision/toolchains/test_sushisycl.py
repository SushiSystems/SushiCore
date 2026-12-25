# test_sushisycl.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what setup does with SushiSYCL, which has no release to download."""

from __future__ import annotations

import pytest

from sushicore.provision.config import ProvisionSettings
from sushicore.provision.dependency_home import DependencyHome
from sushicore.provision.install_context import InstallContext
from sushicore.provision.toolchains.sushisycl import SushiSyclToolchain
from sushicore.provision.toolchains.toolchain import ToolchainEnv

pytestmark = pytest.mark.medium


def _install(home, recording_console) -> tuple[bool, dict[str, str]]:
    """Run the installer against the dependency root *home*."""
    ctx = InstallContext(cfg=ProvisionSettings(platform="linux"), home=DependencyHome(lambda: home))
    env = ToolchainEnv(console=recording_console, managers=[], mgr=None, vcpkg=None,
                       install_oneapi=lambda _ctx: True)
    return SushiSyclToolchain().install(ctx, env), dict(ctx.resolved_paths)


def test_an_installed_package_is_recorded(tmp_path, recording_console):
    """Check that a package below the dependency root becomes the setting sushisycl_root."""
    config = tmp_path / "toolchains/sushisycl/lib/cmake/SushiSYCL/SushiSYCLConfig.cmake"
    config.parent.mkdir(parents=True)
    config.write_text("", encoding="utf-8")
    ok, paths = _install(tmp_path, recording_console)
    assert ok
    assert paths == {"sushisycl_root": str((tmp_path / "toolchains" / "sushisycl").resolve())}


def test_without_a_package_setup_fails_and_names_the_setting(tmp_path, recording_console):
    """Check that a run which asked for it does not report success."""
    ok, paths = _install(tmp_path, recording_console)
    assert (ok, paths) == (False, {})
    assert "sushisycl_root" in recording_console.texts("error")[0]
