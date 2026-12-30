# test_toolkit_environment.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what an installed toolkit puts into an environment."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.gpu.registry import BACKENDS
from sushicore.provision.gpu.toolkit_environment import ToolkitEnvironment
from sushicore.provision.install_location import ToolkitInstall
from sushicore.provision.toolchains.sycl_toolchain import SearchFolders

pytestmark = pytest.mark.small


def test_rocm_names_its_root_and_both_of_its_folders():
    """Windows finds the HIP runtime beside the programs, and Linux among the libraries."""
    root = Path("rocm")
    rocm = next(spec for spec in BACKENDS if spec.vendor == "rocm")

    assert rocm.environment(ToolkitInstall(root, None)) == ToolkitEnvironment(
        {"ROCM_PATH": str(root), "SY_AMD_TOOLS": str(root / "lib" / "llvm")}, SearchFolders((str(root / "bin"),), (str(root / "lib"),)))
