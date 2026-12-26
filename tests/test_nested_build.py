# test_nested_build.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests how a nested build receives the choices of the build above it."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from sushicore.environment_memory import MemoryEnvironment
from sushicore.nested_build import handed_down, is_handed_down, take_choices

pytestmark = pytest.mark.small


@dataclass
class _Settings:
    """The settings of a module that compiles SYCL."""

    toolchain: str = "intel-llvm"
    sushisycl_root: str = "/own"
    stack_cxx: str = ""
    stack_gpus: str = ""
    cmake_exe: str = "cmake"


@dataclass
class _Plain:
    """The settings of a module that knows no toolchain."""

    cxx: str = "c++"


def test_what_is_handed_down_arrives_in_the_same_fields():
    """Check the toolchain's name and its paths, with the compiler and the GPUs beside them."""
    variables = {**handed_down({"toolchain": "sushisycl", "sushisycl_root": "/above"}),
                 "SUSHISTACK_CXX": "/above/c++", "SUSHISTACK_GPUS": "nvidia:sm_86"}
    taken = take_choices(_Settings(), MemoryEnvironment(variables))
    assert taken == _Settings("sushisycl", "/above", "/above/c++", "nvidia:sm_86")


def test_nothing_handed_down_leaves_the_settings():
    """Check that an unset and an empty variable change nothing."""
    empty = MemoryEnvironment({"SUSHISTACK_SYCL_TOOLCHAIN": ""})
    assert take_choices(_Settings(), empty) == _Settings()


def test_a_module_without_the_fields_takes_nothing():
    """Check that a module that compiles no SYCL is not given a field it does not declare."""
    variables = handed_down({"toolchain": "sushisycl"})
    assert take_choices(_Plain(), MemoryEnvironment(variables)) == _Plain()


@pytest.mark.parametrize("variable, expected", [
    ("SUSHISTACK_SYCL_TOOLCHAIN", True), ("sushistack_sycl_llvm_root", True),
    ("SUSHISTACK_CXX", True), ("Sushistack_Gpus", True), ("SUSHISTACK_HOME", False),
    ("PATH", False)])
def test_the_variables_of_a_choice_are_told_from_the_others(variable, expected):
    """Check the names a nested build does not inherit, whatever their case."""
    assert is_handed_down(variable) is expected
