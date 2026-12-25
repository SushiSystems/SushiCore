# test_intel_llvm.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that the intel/llvm answers come from the bundle, and from PATH where there is none."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.toolchains.building.intel_llvm import IntelLlvmBuilding
from sushicore.provision.toolchains.building.llvm_bundle import bundle_root

from ..invented_toolchain import memory_search

pytestmark = pytest.mark.small

K_BUNDLE = "/deps/llvm"


def _with_bundle():
    """Return a search of a Linux machine whose settings name a bundle."""
    return memory_search({f"{K_BUNDLE}/bin/clang++"}, llvm_root=K_BUNDLE)


def test_a_bundle_answers_for_the_compiler_the_folders_and_the_settings():
    """Check that the four answers name one install."""
    search = _with_bundle()
    building = IntelLlvmBuilding()
    root = Path(K_BUNDLE)
    folders = building.search_folders(search)
    assert bundle_root(search) == root
    assert Path(building.compiler(search)) == root / "bin" / "clang++"
    assert folders.programs[0] == str(root / "bin")
    assert folders.libraries == (str(root / "lib"),)
    assert building.settings(search) == {"llvm_root": str(root)}


def test_a_machine_without_a_bundle_is_given_the_bare_name():
    """Check that nothing is claimed to be installed and that CMake still gets a compiler."""
    search = memory_search()
    building = IntelLlvmBuilding()
    assert not building.is_installed(search)
    assert building.program(search) == ""
    assert building.compiler(search) == "clang++"
    assert building.search_folders(search).programs == ()
    assert building.settings(search) == {}
