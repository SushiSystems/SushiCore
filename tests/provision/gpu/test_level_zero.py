# test_level_zero.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the Level Zero backend spec and its loader locator."""

from __future__ import annotations

import pathlib
from types import SimpleNamespace

import pytest

from sushicore.provision.gpu.backend import ToolkitInstall
from sushicore.provision.gpu.level_zero import LinuxLevelZeroLocator

_CFG = SimpleNamespace(platform="linux")


@pytest.mark.medium
@pytest.mark.parametrize(("installed", "dry_run", "succeeds", "warnings"), [
    (True, False, True, []), (False, True, True, []),
    (False, False, False,
     ["The Level Zero loader is not installed; the build uses the CPU path."]),
], ids=["installed", "dry run", "missing"])
def test_level_zero_reports_whether_the_packages_brought_the_loader(
        tmp_path, recording_console, installed, dry_run, succeeds, warnings):
    """Check that a run whose packages left no loader fails and says what the build uses."""
    if installed:
        (tmp_path / "libze_loader.so.1").write_text("")
    locator = LinuxLevelZeroLocator(find_library=lambda name: None, lib_dirs=[str(tmp_path)])

    assert locator.provision(_CFG, dry_run=dry_run, console=recording_console) is succeeds
    assert recording_console.texts("warn") == warnings


@pytest.mark.small
def test_level_zero_locator_takes_the_directory_find_library_names():
    """Check that the folder of the path the library lookup returns is the root."""
    locator = LinuxLevelZeroLocator(
        find_library=lambda name: "/usr/lib/x86_64-linux-gnu/libze_loader.so.1", lib_dirs=())

    assert locator.locate(_CFG) == ToolkitInstall(
        root=pathlib.Path("/usr/lib/x86_64-linux-gnu"), version=None)


@pytest.mark.medium
def test_level_zero_locator_falls_back_to_the_known_lib_dirs(tmp_path):
    """Check that a directory holding the loader is found when the lookup finds nothing."""
    (tmp_path / "libze_loader.so.1").write_text("")
    locator = LinuxLevelZeroLocator(find_library=lambda name: None, lib_dirs=[str(tmp_path)])

    assert locator.locate(_CFG) == ToolkitInstall(root=tmp_path, version=None)
    assert locator.locate_for(_CFG, ("any",)) == locator.locate(_CFG)


@pytest.mark.medium
def test_level_zero_locator_reports_nothing_when_the_loader_is_absent(tmp_path):
    """Check that no loader in any directory gives no install."""
    locator = LinuxLevelZeroLocator(find_library=lambda name: None, lib_dirs=[str(tmp_path)])

    assert locator.locate(_CFG) is None
