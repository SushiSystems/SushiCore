# test_toolchain_tree.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the name of a toolchain's build tree and the tree a build refuses."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.errors import ConfigError
from sushicore.toolchain_tree import refuse_another_toolchain, toolchain_base, toolchain_folder

pytestmark = pytest.mark.small


@pytest.mark.parametrize("base, toolchain, expected", [
    ("default", "intel-llvm", "default"),
    ("asan", "intel-llvm", "asan"),
    ("default", "sushisycl", "sushisycl"),
    ("asan", "sushisycl", "asan-sushisycl"),
])
def test_only_a_toolchain_that_is_not_the_default_names_the_tree(base, toolchain, expected):
    """Check that the trees there are keep their names."""
    assert toolchain_base(base, toolchain) == expected


def test_a_folder_that_names_its_build_type_takes_the_word_before_it():
    """Check the folder of a sanitizer type, which a CLI names outright."""
    assert toolchain_folder("asan-release", "sushisycl") == "asan-sushisycl-release"
    assert toolchain_folder("asan-release", "intel-llvm") == "asan-release"


def test_a_tree_of_another_toolchain_is_refused():
    """Check that the message names both toolchains."""
    with pytest.raises(ConfigError, match="intel-llvm.*sushisycl"):
        refuse_another_toolchain(Path("build/x"), "sushisycl", lambda _tree, _entry: "intel-llvm")


@pytest.mark.parametrize("cached", ["sushisycl", None])
def test_a_tree_of_the_same_toolchain_or_a_new_one_is_taken(cached):
    """Check that a reconfigure and a first configure go on."""
    refuse_another_toolchain(Path("build/x"), "sushisycl", lambda _tree, _entry: cached)
