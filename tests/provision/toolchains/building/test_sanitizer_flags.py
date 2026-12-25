# test_sanitizer_flags.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the AddressSanitizer flags and the compilers that take a sanitizer build."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.toolchains.building.sanitizer_flags import (
    K_ASAN_FLAGS, K_ASAN_FLAGS_WINDOWS, host_pass_only)
from sushicore.provision.toolchains.registry import DEFAULT_REGISTRY

from ..invented_toolchain import memory_search

pytestmark = pytest.mark.small

K_HOST_PASS_ONLY = ("-Xarch_host -fsanitize=address,undefined "
                    "-Xarch_host -fno-sanitize-recover=undefined -fno-omit-frame-pointer -g -O1")


@pytest.mark.parametrize(("name", "linux", "windows"), [
    ("intel-llvm", K_ASAN_FLAGS, K_ASAN_FLAGS_WINDOWS),
    ("sushisycl", K_ASAN_FLAGS, K_ASAN_FLAGS_WINDOWS),
    ("oneapi", K_HOST_PASS_ONLY, K_ASAN_FLAGS_WINDOWS),
    ("adaptivecpp", K_ASAN_FLAGS, K_ASAN_FLAGS),
])
def test_a_compiler_with_a_device_pass_sanitizes_the_host_pass(name, linux, windows):
    """Check that icpx and every Windows clang++ keep the flags from their device pass."""
    toolchain = DEFAULT_REGISTRY.building(name)
    assert toolchain.sanitizer_flags(memory_search()) == linux
    assert toolchain.sanitizer_flags(memory_search(platform="windows")) == windows


def test_only_the_sanitizer_flags_are_given_to_the_host_pass():
    """Check that the debug and optimisation flags reach both passes."""
    assert host_pass_only(K_ASAN_FLAGS) == K_HOST_PASS_ONLY


def test_oneapi_sanitizes_with_acpp_before_the_bundle():
    """Check the substitutes for icpx, whose own sanitizer runtime Linux does not get."""
    bundle = {"/llvm/bin/clang++"}
    oneapi = DEFAULT_REGISTRY.building("oneapi")
    both = memory_search(bundle, on_path={"acpp": "/usr/bin/acpp"}, llvm_root="/llvm")
    alone = memory_search(bundle, llvm_root="/llvm")
    assert [Path(cxx).name for _cc, cxx in oneapi.sanitizer_substitutes(both)] == [
        "acpp", "clang++"]
    assert [Path(cxx).name for _cc, cxx in oneapi.sanitizer_substitutes(alone)] == ["clang++"]
    assert oneapi.sanitizer_substitutes(memory_search()) == ()
