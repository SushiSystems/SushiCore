# test_llvm_bundle.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which intel/llvm bundle compiles the host code."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.toolchains.building.llvm_bundle import (
    bundle_compiler_pair, bundle_root, sanitizer_folders)

from ..invented_toolchain import memory_search

K_ROOTS = (Path("/home"),)


@pytest.mark.small
@pytest.mark.parametrize(("files", "expected"), [
    ({"/pinned/bin/clang++", "/home/toolchains/llvm-sycl/bin/clang++"}, "/pinned"),
    ({"/home/toolchains/llvm-sycl/bin/clang++"}, "/home/toolchains/llvm-sycl"),
    ({"/home/toolchains/llvm-sycl-nightly/bin/clang++"}, "/home/toolchains/llvm-sycl-nightly"),
    (set(), None),
], ids=["the pinned one", "the installed one", "the nightly one", "none"])
def test_a_bundle_counts_when_it_holds_a_clang(files, expected):
    """Check the order of the pinned and the installed bundles."""
    found = bundle_root(memory_search(files, roots=K_ROOTS, llvm_root="/pinned"))
    assert found == (None if expected is None else Path(expected))


@pytest.mark.small
def test_the_c_compiler_lies_beside_the_cxx_one():
    """Check the pair a build without SYCL compiles with."""
    search = memory_search({"/pinned/bin/clang++.exe"}, platform="windows", llvm_root="/pinned")
    pair = bundle_compiler_pair(search)
    assert pair is not None
    assert [Path(name).name for name in pair] == ["clang.exe", "clang++.exe"]


@pytest.mark.medium
def test_the_sanitizer_folders_exist_on_windows_only(tmp_path):
    """Check that the folder of the sanitizer DLLs is found below the bundle."""
    folder = tmp_path / "lib" / "clang" / "23" / "lib" / "windows"
    folder.mkdir(parents=True)
    held = {(tmp_path / "bin" / name).as_posix() for name in ("clang++", "clang++.exe")}
    given = {"llvm_root": str(tmp_path)}
    assert sanitizer_folders(memory_search(held, platform="windows", **given)) == (str(folder),)
    assert sanitizer_folders(memory_search(held, **given)) == ()
