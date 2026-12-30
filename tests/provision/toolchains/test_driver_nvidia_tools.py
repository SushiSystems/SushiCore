# test_driver_nvidia_tools.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests finding the NVIDIA tools sushisycl++ compiles with."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.config import ProvisionSettings
from sushicore.provision.dependency_home import DependencyHome
from sushicore.provision.toolchains.driver_nvidia_tools import DriverNvidiaTools
from sushicore.provision.toolchains.nvidia_tools import tools_root

from .sushisycl_fakes import K_SETTINGS, plant_package

pytestmark = pytest.mark.medium


def _tools(folder: Path) -> Path:
    """Write a ``ptxas`` below *folder* and return the folder."""
    (folder / "bin").mkdir(parents=True)
    (folder / "bin" / "ptxas").write_bytes(b"")
    return folder


def _found(home: Path, package: Path | None = None, **environ: str) -> tuple[Path | None, bool]:
    """Return the folder found for a home at *home* and whether it is setup's own."""
    settings = ProvisionSettings(platform="linux", sushisycl_root=str(package or ""))
    toolkit = DriverNvidiaTools(DependencyHome(lambda: home), environ).locate(settings)
    return toolkit.folder, toolkit.is_ours


def test_the_folder_the_package_names_is_found(tmp_path):
    """Check the setting a person or setup wrote."""
    cuda = _tools(tmp_path / "cuda")
    package = plant_package(tmp_path / "package",
                            K_SETTINGS.replace("nvidia_tools = ''", f"nvidia_tools = '{cuda}'"))
    assert _found(tmp_path / "home", package) == (cuda, False)


def test_the_variable_comes_before_the_package(tmp_path):
    """Check the order the driver itself reads."""
    cuda = _tools(tmp_path / "cuda")
    package = plant_package(tmp_path / "package",
                            K_SETTINGS.replace("nvidia_tools = ''", "nvidia_tools = '/nowhere'"))
    assert _found(tmp_path / "home", package, SY_NVIDIA_TOOLS=str(cuda)) == (cuda, False)


def test_a_package_that_names_none_compiles_for_no_nvidia_gpu(tmp_path):
    """Check that fetched tools the driver is not told of do not count."""
    _tools(tools_root(DependencyHome(lambda: tmp_path)))
    assert _found(tmp_path, plant_package(tmp_path / "package")) == (None, False)


def test_the_fetched_tools_count_while_there_is_no_package(tmp_path):
    """Check that a setup that is about to install the package fetches nothing again."""
    fetched = _tools(tools_root(DependencyHome(lambda: tmp_path)))
    assert _found(tmp_path) == (fetched, True)


def test_a_folder_without_ptxas_is_not_found(tmp_path):
    """Check that a half removed folder is asked for again."""
    tools_root(DependencyHome(lambda: tmp_path)).mkdir(parents=True)
    assert _found(tmp_path) == (None, False)
