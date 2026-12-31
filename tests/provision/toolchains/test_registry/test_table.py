# test_table.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the table of toolchains: its order, its lookups and what it refuses."""

from __future__ import annotations

import pytest

from sushicore.provision.config import K_DEFAULT_TOOLCHAIN
from sushicore.provision.toolchains.registry import (
    DEFAULT_REGISTRY, ToolchainRegistry, ToolchainRow, ToolchainTableError, UnknownToolchainError)
from sushicore.provision.toolchains.sycl_toolchain import SyclToolchain
from sushicore.provision.toolchains.toolchain import Toolchain

from ..invented_toolchain import InventedBuilding, InventedInstaller, invented_row

pytestmark = pytest.mark.small


def test_the_table_lists_the_four_toolchains_in_the_order_they_install():
    """Check that the declared set is intel-llvm, AdaptiveCpp, oneAPI, then SushiSYCL."""
    assert DEFAULT_REGISTRY.names() == ("intel-llvm", "adaptivecpp", "oneapi", "sushisycl")


def test_the_table_and_the_settings_have_one_default():
    """Check that the default setting and the table agree."""
    assert DEFAULT_REGISTRY.default.name == K_DEFAULT_TOOLCHAIN


def test_a_default_no_row_has_is_refused():
    """Check that a table cannot name a toolchain it does not hold."""
    with pytest.raises(ToolchainTableError, match="dpcpp"):
        ToolchainRegistry(DEFAULT_REGISTRY.rows(), default="dpcpp")


def test_a_shared_compiler_belongs_to_dpcpp_when_another_toolchain_is_chosen():
    """Check that a `clang++` means what it means to CMake, whichever toolchain is the default."""
    chosen = DEFAULT_REGISTRY.building("oneapi")
    assert DEFAULT_REGISTRY.of_compiler("/opt/bin/clang++", chosen).name == "intel-llvm"


@pytest.mark.parametrize("row", DEFAULT_REGISTRY.rows(), ids=lambda row: row.name)
def test_each_row_answers_setup_and_the_build(row):
    """Check that the two halves of each row satisfy the two protocols."""
    assert isinstance(row.installer, Toolchain)
    assert isinstance(row.building, SyclToolchain)


def test_a_name_no_row_has_is_refused_with_the_known_ones():
    """Check that the answer to a typing error is the list."""
    with pytest.raises(UnknownToolchainError) as error:
        DEFAULT_REGISTRY.building("dpcpp")
    assert all(name in str(error.value) for name in ("dpcpp", *DEFAULT_REGISTRY.names()))


@pytest.mark.parametrize("rows", [
    (),
    (invented_row("one"), invented_row("one")),
    (ToolchainRow(InventedInstaller("one"), InventedBuilding("two")),),
], ids=["no row", "two rows of one name", "a row of two toolchains"])
def test_a_malformed_table_is_refused(rows):
    """Check that a table is checked when it is made."""
    with pytest.raises(ToolchainTableError):
        ToolchainRegistry(rows)


@pytest.mark.parametrize(("compiler", "chosen", "expected"), [
    ("/opt/llvm/bin/clang++", "sushisycl", "sushisycl"),
    ("C:/llvm/bin/clang++.exe", "sushisycl", "sushisycl"),
    ("/opt/intel/bin/icpx", "sushisycl", "oneapi"),
    ("/usr/bin/clang++-23", "sushisycl", "sushisycl"),
])
def test_the_chosen_toolchain_answers_for_a_compiler_it_shares(compiler, chosen, expected):
    """Check that intel-llvm and sushisycl, which compile with one clang++, are told apart."""
    found = DEFAULT_REGISTRY.of_compiler(compiler, DEFAULT_REGISTRY.building(chosen))
    assert found.name == expected
