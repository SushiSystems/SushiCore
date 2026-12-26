# test_package_environment.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for the environment of a library build."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from sushicore.build_purpose import K_RUNS_ON_VARIABLE
from sushicore.provision.sushi_packages.toolchain_choice import ToolchainChoice
from sushicore.provision.sushi_packages.package_environment import (
    K_COMPILER,
    K_IMPORT_PATH,
    K_MARKER,
    PackageEnvironment,
    package_variable,
)

pytestmark = pytest.mark.small

#: The folder of the library's CLI in every test.
K_SOURCE = Path("/log/cli")


@pytest.mark.parametrize("name, variable", [
    ("sushiruntime", "SUSHIRUNTIME_PACKAGE"),
    ("sushilog", "SUSHILOG_PACKAGE"),
])
def test_the_variable_is_the_upper_case_name_with_package(name, variable):
    """Check the spelling of the variable that hands a prefix down."""
    assert package_variable(name) == variable


def test_the_environment_carries_the_compiler():
    """Check that the compiler variable holds the compiler given."""
    assert PackageEnvironment({}).assemble("clang++", {}, K_SOURCE)[K_COMPILER] == "clang++"


def test_the_environment_carries_the_nested_marker():
    """Check that the nested marker is set."""
    assert PackageEnvironment({}).assemble("clang++", {}, K_SOURCE)[K_MARKER] == "1"


def test_the_environment_holds_one_variable_per_package_below():
    """Check that each package below is named by its own variable holding its prefix."""
    env = PackageEnvironment({}).assemble(
        "clang++", {"sushilog": Path("/p/log"), "sushiruntime": Path("/p/rt")}, K_SOURCE)
    assert (env["SUSHILOG_PACKAGE"], env["SUSHIRUNTIME_PACKAGE"]) == (
        str(Path("/p/log")), str(Path("/p/rt")))


def test_the_environment_keeps_the_variables_of_the_parent():
    """Check that a variable of the parent unrelated to packages is kept."""
    assert PackageEnvironment({"PATH": "/bin"}).assemble("clang++", {}, K_SOURCE)["PATH"] == "/bin"


def test_no_dir_variable_is_set():
    """Check that no variable ending in _DIR is added."""
    env = PackageEnvironment({}).assemble("c", {"sushilog": Path("/p")}, K_SOURCE)
    assert not [key for key in env if key.endswith("_DIR")]


def test_a_package_variable_of_the_parent_is_replaced():
    """Check that a variable the parent had for a library not below is dropped."""
    parent = {"SUSHIBLAS_PACKAGE": "/old", "SUSHILOG_PACKAGE": "/old-log"}
    env = PackageEnvironment(parent).assemble("c", {"sushilog": Path("/new")}, K_SOURCE)
    assert "SUSHIBLAS_PACKAGE" not in env
    assert env["SUSHILOG_PACKAGE"] == str(Path("/new"))


def test_own_toolchain_omits_compiler_variable():
    """Check that pass_compiler=False strips SUSHISTACK_CXX for own-toolchain libraries."""
    env = PackageEnvironment({K_COMPILER: "cl.exe", "PATH": "/bin"}).assemble(
        "cl.exe", {"sushilog": Path("/p")}, K_SOURCE, pass_compiler=False)
    assert K_COMPILER not in env
    assert env["SUSHILOG_PACKAGE"] == str(Path("/p"))


def test_the_cli_of_the_library_is_imported_first():
    """Check that the library's CLI comes before the folders the parent names."""
    env = PackageEnvironment({K_IMPORT_PATH: "own"}).assemble("c", {}, K_SOURCE)
    assert env[K_IMPORT_PATH].split(os.pathsep) == [str(K_SOURCE), "own"]


def test_the_import_path_names_no_empty_folder():
    """Check that a parent without an import path adds nothing, since Python reads that as here."""
    assert PackageEnvironment({}).assemble("c", {}, K_SOURCE)[K_IMPORT_PATH] == str(K_SOURCE)


@pytest.mark.parametrize("pass_compiler", [True, False])
def test_the_toolchain_and_its_paths_go_down_whatever_compiles_the_library(pass_compiler):
    """Check that a library with a compiler of its own is still built with the chosen toolchain."""
    choice = ToolchainChoice("sushisycl", "/llvm/clang++", "id", {"sushisycl_root": "/opt/sycl"})
    env = PackageEnvironment({}).assemble("c", {}, K_SOURCE, pass_compiler=pass_compiler,
                                          toolchain=choice)
    assert env["SUSHISTACK_SYCL_TOOLCHAIN"] == "sushisycl"
    assert env["SUSHISTACK_SYCL_SUSHISYCL_ROOT"] == "/opt/sycl"


@pytest.mark.parametrize("gpus, handed", [("nvidia:sm_86", "nvidia:sm_86"), ("none", "none"),
                                          ("", None)])
def test_the_gpus_go_down_and_those_of_the_parent_do_not(gpus, handed):
    """Check that a package without a list of its own does not take the one of the shell."""
    parent = {"SUSHISTACK_GPUS": "amd:gfx1036"}
    env = PackageEnvironment(parent).assemble("c", {}, K_SOURCE, gpus=gpus)
    assert env.get("SUSHISTACK_GPUS") == handed


def test_the_toolchain_of_the_parent_is_replaced():
    """Check that a path the chosen toolchain does not name is not inherited."""
    parent = {"SUSHISTACK_SYCL_TOOLCHAIN": "oneapi", "SUSHISTACK_SYCL_ICX_COMPILER": "/icx"}
    env = PackageEnvironment(parent).assemble("c", {}, K_SOURCE,
                                              toolchain=ToolchainChoice("intel-llvm", "clang++"))
    assert env["SUSHISTACK_SYCL_TOOLCHAIN"] == "intel-llvm"
    assert "SUSHISTACK_SYCL_ICX_COMPILER" not in env


def test_a_nested_build_ignores_the_purpose_of_the_shell():
    env = PackageEnvironment({K_RUNS_ON_VARIABLE: "any-machine"}).assemble("c", {}, K_SOURCE)
    assert env[K_RUNS_ON_VARIABLE] == "this-machine"
