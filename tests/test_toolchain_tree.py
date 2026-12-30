# test_toolchain_tree.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the former name of a toolchain's build tree and the tree a build refuses."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.errors import ConfigError
from sushicore.toolchain_tree import refuse_another_toolchain, toolchain_base

pytestmark = pytest.mark.small


@pytest.mark.parametrize("base, toolchain, expected", [
    ("default", "intel-llvm", "default"),
    ("asan", "intel-llvm", "asan"),
    ("default", "sushisycl", "sushisycl"),
    ("asan", "sushisycl", "asan-sushisycl"),
])
def test_a_former_name_says_every_toolchain_but_intel_llvm(base, toolchain, expected):
    """Check the deprecated function a CLI of an earlier release calls."""
    with pytest.deprecated_call():
        assert toolchain_base(base, toolchain) == expected


def test_a_tree_of_another_toolchain_is_refused():
    """Check that the message names both toolchains."""
    with pytest.raises(ConfigError, match="intel-llvm.*sushisycl"):
        refuse_another_toolchain(Path("build/x"), "sushisycl", lambda _tree, _entry: "intel-llvm")


@pytest.mark.parametrize("cached", ["sushisycl", None])
def test_a_tree_of_the_same_toolchain_or_a_new_one_is_taken(cached):
    """Check that a reconfigure and a first configure go on."""
    refuse_another_toolchain(Path("build/x"), "sushisycl", lambda _tree, _entry: cached)
