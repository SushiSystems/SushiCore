# test_sycl_toolchain.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what a build learns from the toolchains of the table."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.toolchains.registry import DEFAULT_REGISTRY
from sushicore.provision.toolchains.sycl_toolchain import setup_command

from .invented_toolchain import memory_search

pytestmark = pytest.mark.small

K_ROOTS = (Path("/home"),)
K_BUNDLE = "/home/toolchains/llvm-sycl/bin/clang++"
K_ACPP = "/home/toolchains/adaptivecpp/bin/acpp"
K_PACKAGE = {"/home/toolchains/sushisycl/lib/cmake/SushiSYCL/SushiSYCLConfig.cmake",
             "/home/toolchains/sushisycl/bin/sushisycl++"}


@pytest.mark.parametrize(("name", "files", "program"), [
    ("intel-llvm", {K_BUNDLE}, K_BUNDLE),
    ("adaptivecpp", {K_ACPP}, K_ACPP),
    ("sushisycl", {K_BUNDLE, *K_PACKAGE}, "/home/toolchains/sushisycl/bin/sushisycl++"),
])
def test_an_installed_toolchain_is_found_below_the_dependency_root(name, files, program):
    """Check the program of each toolchain that setup or another CLI puts in a root."""
    toolchain = DEFAULT_REGISTRY.building(name)
    found = memory_search(files, roots=K_ROOTS)
    empty = memory_search(roots=K_ROOTS)
    assert toolchain.is_installed(found) and not toolchain.is_installed(empty)
    assert Path(toolchain.program(found)) == Path(program)
    assert toolchain.program(empty) == ""


@pytest.mark.parametrize("name", ["adaptivecpp", "oneapi"])
def test_a_toolchain_that_installs_for_the_whole_machine_is_found_on_path(name):
    """Check that a compiler on PATH alone counts as installed."""
    toolchain = DEFAULT_REGISTRY.building(name)
    compiler = toolchain.compilers[1]
    search = memory_search(on_path={compiler: f"/usr/bin/{compiler}"})
    assert toolchain.is_installed(search)
    assert toolchain.compiler(search) == f"/usr/bin/{compiler}"


@pytest.mark.parametrize(("name", "platform", "compiler"), [
    ("intel-llvm", "linux", "clang++"), ("sushisycl", "windows", "clang++"),
    ("adaptivecpp", "linux", "acpp"), ("oneapi", "linux", "icpx"), ("oneapi", "windows", "icx-cl"),
])
def test_a_missing_compiler_is_left_to_path_by_its_name(name, platform, compiler):
    """Check that CMake still gets a name it can look up, or report as missing."""
    assert DEFAULT_REGISTRY.building(name).compiler(memory_search(platform=platform)) == compiler


@pytest.mark.parametrize("name", ["intel-llvm", "adaptivecpp", "oneapi"])
def test_setup_is_the_advice_for_a_toolchain_it_installs(name):
    """Check that the advice names the module's own command."""
    advice = DEFAULT_REGISTRY.building(name).install_advice("sb")
    assert advice == setup_command("sb", name) == f"sb setup --toolchain {name}"


def test_the_paths_written_to_the_settings_are_those_of_the_found_files():
    """Check that each toolchain records its own settings, SushiSYCL its host compiler too."""
    search = memory_search({K_BUNDLE, K_ACPP, *K_PACKAGE}, roots=K_ROOTS)

    def settings(name: str) -> dict[str, Path]:
        found = DEFAULT_REGISTRY.building(name).settings(search)
        return {field: Path(value) for field, value in found.items()}

    bundle = Path("/home/toolchains/llvm-sycl")
    assert settings("intel-llvm") == {"llvm_root": bundle}
    assert settings("adaptivecpp") == {"acpp_exe": Path(K_ACPP)}
    assert settings("sushisycl") == {"sushisycl_root": Path("/home/toolchains/sushisycl"),
                                     "llvm_root": bundle}
    assert settings("oneapi") == {}


def test_only_sushisycl_hands_cmake_a_package_folder():
    """Check that the other trees get no argument of their own."""
    search = memory_search(K_PACKAGE, roots=K_ROOTS)
    given = {row.name: row.building.definitions(search) for row in DEFAULT_REGISTRY.rows()}
    folder = given.pop("sushisycl")
    assert folder[0].startswith("-DSushiSYCL_DIR=")
    assert folder[0].endswith("/toolchains/sushisycl/lib/cmake/SushiSYCL")
    assert set(given.values()) == {()}


def test_only_oneapi_names_a_script():
    """The others would run against oneAPI's libraries if its script were sourced for them."""
    search = memory_search({"/opt/intel/oneapi/setvars.sh"}, oneapi_root="/opt/intel/oneapi")
    scripts = {row.name: row.building.environment_script(search)
               for row in DEFAULT_REGISTRY.rows()}
    script = scripts.pop("oneapi")
    assert script is not None and script.path == Path("/opt/intel/oneapi/setvars.sh")
    assert set(scripts.values()) == {None}
