# test_tree_name.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the folder a build tree has, and which trees are used on under their former name."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.tree_name import TreeName

pytestmark = pytest.mark.small

K_ROOT = Path("repo")


@pytest.mark.parametrize("name, folder, former", [
    (TreeName("intel-llvm", "Debug"), "intel-llvm-debug", ("default-debug",)),
    (TreeName("sushisycl", "Release"), "sushisycl-release", ("sushisycl-release",)),
    (TreeName("sushisycl", "Debug", features=("distributed",)),
     "sushisycl-debug-distributed",
     ("sushisycl-distributed-debug", "distributed-sushisycl-debug")),
    (TreeName("intel-llvm", "Release", "asan"), "intel-llvm-release-asan", ("asan-release",)),
    (TreeName("clang", "Debug", features=("native",)), "clang-debug-native", ("native-debug",)),
    (TreeName("oneapi", "RelWithDebInfo", "tsan", ("distributed", "any-machine")),
     "oneapi-relwithdebinfo-tsan-distributed-any-machine",
     ("tsan-oneapi-distributed-any-machine-relwithdebinfo",
      "tsan-distributed-any-machine-oneapi-relwithdebinfo")),
])
def test_a_tree_is_named_by_its_compiler_its_type_and_its_flags(name, folder, former):
    assert (name.folder, name.former) == (folder, former)


def _holding(*trees: str, compiler: str = "/usr/bin/clang++"):
    """Returns the reader of a disk on which the folders *trees* of `build/` are configured."""
    caches = {K_ROOT / "build" / tree: {"CMAKE_HOME_DIRECTORY": "repo",
                                        "CMAKE_CXX_COMPILER": compiler} for tree in trees}
    return lambda tree, entry: caches.get(tree, {}).get(entry)


@pytest.mark.parametrize("configured, used", [
    ((), "intel-llvm-debug"),
    (("default-debug",), "default-debug"),
    (("default-debug", "intel-llvm-debug"), "intel-llvm-debug"),
    (("default-release",), "intel-llvm-debug"),
])
def test_a_tree_configured_under_its_former_name_is_used_on(configured, used):
    found = TreeName("intel-llvm", "Debug").directory(K_ROOT, _holding(*configured))
    assert found == K_ROOT / "build" / used


@pytest.mark.parametrize("compiler, used", [
    ("C:/VS/bin/cl.exe", "clang-debug"), ("C:/llvm/bin/clang++.exe", "default-debug"),
    (None, "default-debug")])
def test_a_former_tree_of_another_compiler_is_left_alone(compiler, used):
    """Check a project without a choice of toolchain, whose former names say no compiler."""
    found = TreeName("clang", "Debug").directory(
        K_ROOT, _holding("default-debug", compiler=compiler))
    assert found == K_ROOT / "build" / used
