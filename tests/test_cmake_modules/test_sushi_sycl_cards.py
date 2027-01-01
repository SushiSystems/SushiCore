# test_sushi_sycl_cards.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which images a machine's cards get, for cards of several generations and new ones.

See docs/design/SYCL_TOOLCHAINS/README.md.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.test_cmake_modules.sycl_tree import K_COMPILERS, SYCLTree, reported, said

pytestmark = pytest.mark.medium

#: The devices intel/llvm's driver has no name for, of those the tests ask for.
K_UNNAMED = ("sm_100", "sm_101", "sm_103", "sm_110", "sm_120", "gfx1250")


@pytest.fixture
def tree(tmp_path: Path, cmake_program: str) -> SYCLTree:
    """Return a project in a temporary folder."""
    return SYCLTree(tmp_path, cmake_program)


def _spelled(tree: SYCLTree, toolchain: str, devices: str) -> str:
    """Return the devices as *toolchain* compiles for them."""
    driver = tree.add_compiler(K_COMPILERS[toolchain], K_UNNAMED)
    return reported(tree.configure(f"sushi_sycl_spell_devices(spelled {devices})\n"
                                   "report(spelled ${spelled})\n", driver,
                                   SUSHI_SYCL_TOOLCHAIN=toolchain))["spelled"]


@pytest.mark.parametrize("toolchain", ["intel-llvm", "oneapi"])
@pytest.mark.parametrize("devices, spelled", [
    ("cpu nvidia_gpu_sm_86 amd_gpu_gfx1200", "spir64;nvidia_gpu_sm_86;amd_gpu_gfx1200"),
    ("cpu nvidia_gpu_sm_89 nvidia_gpu_sm_86", "spir64;nvidia_gpu_sm_86"),
    ("cpu nvidia_gpu_sm_120", "spir64;nvidia_gpu_sm_90"),
    ("cpu nvidia_gpu_sm_120 nvidia_gpu_sm_61", "spir64;nvidia_gpu_sm_61"),
    ("cpu amd_gpu_gfx1030 amd_gpu_gfx1200", "spir64;amd_gpu_gfx1030;amd_gpu_gfx1200"),
], ids=["two_makers", "two_generations", "newer_than_the_compiler", "oldest_and_newest",
        "two_amd_cards"])
def test_every_nvidia_card_of_a_machine_runs_the_one_image(tree, toolchain, devices, spelled):
    """DPC++'s runtime hands a card the first NVIDIA image, so an RTX 3080 got an RTX 4090's."""
    assert _spelled(tree, toolchain, devices) == spelled


def test_sushisycl_keeps_an_image_for_each_card(tree):
    """Its runtime matches the architecture of an image with the card."""
    assert _spelled(tree, "sushisycl", "cpu nvidia_gpu_sm_86 nvidia_gpu_sm_120") == (
        "nvidia_gpu_sm_86;nvidia_gpu_sm_120;host")


def test_the_choice_of_one_image_is_said_once(tree):
    """A person sees why the RTX 50 is served by older code, and not once per target."""
    driver = tree.add_compiler("clang++", K_UNNAMED)
    result = tree.configure("sushi_sycl_spell_devices(first nvidia_gpu_sm_120)\n"
                            "sushi_sycl_spell_devices(second nvidia_gpu_sm_120)\n", driver,
                            SUSHI_SYCL_TOOLCHAIN="intel-llvm")

    assert said(result).count("one image for nvidia_gpu_sm_90 serves nvidia_gpu_sm_120") == 1


@pytest.mark.parametrize("toolchain, device, taken", [
    ("intel-llvm", "amd_gpu_gfx1200", "TRUE"),
    ("intel-llvm", "amd_gpu_gfx1250", "FALSE"),
    ("intel-llvm", "nvidia_gpu_sm_120", "TRUE"),
    ("oneapi", "amd_gpu_gfx1250", "FALSE"),
    ("sushisycl", "nvidia_gpu_sm_120", "TRUE"),
    ("sushisycl", "nvidia_gpu_sm_61", "FALSE"),
    ("sushisycl", "amd_gpu_gfx10-3-generic", "TRUE"),
    ("sushisycl", "amd_gpu_gfx9-4-generic", "FALSE"),
    ("sushisycl", "amd_gpu_gfx906", "FALSE"),
    ("adaptivecpp", "amd_gpu_gfx1250", "TRUE"),
])
def test_a_toolchain_says_which_cards_it_compiles_for(tree, toolchain, device, taken):
    """No older code runs on a newer AMD GPU, so a build has to leave such a card out."""
    driver = tree.add_compiler(K_COMPILERS[toolchain], K_UNNAMED)
    result = tree.configure(f"sushi_sycl_takes_device(taken {device})\nreport(taken ${{taken}})\n",
                            driver, SUSHI_SYCL_TOOLCHAIN=toolchain)

    assert reported(result)["taken"] == taken


@pytest.mark.parametrize("toolchain, device, brought", [
    ("sushisycl", "nvidia_gpu_sm_86", "TRUE"),
    ("sushisycl", "nvidia_gpu_sm_", "TRUE"),
    ("sushisycl", "amd_gpu_gfx1200", "FALSE"),
    ("intel-llvm", "nvidia_gpu_sm_86", "FALSE"),
    ("oneapi", "nvidia_gpu_sm_86", "FALSE"),
    ("adaptivecpp", "nvidia_gpu_sm_86", "FALSE"),
])
def test_a_toolchain_says_which_cards_it_brings_the_tools_for(tree, toolchain, device, brought):
    """A build that looked for nvcc left the NVIDIA GPU out, though SushiSYCL never runs it."""
    result = tree.configure(f"sushi_sycl_brings_gpu_tools(brought {device})\n"
                            "report(brought ${brought})\n", K_COMPILERS[toolchain],
                            SUSHI_SYCL_TOOLCHAIN=toolchain)

    assert reported(result)["brought"] == brought


def _portable(tree: SYCLTree, toolchain: str, tuned: str = "") -> list[str]:
    """Return the devices *toolchain* adds to the *tuned* ones for machines nobody has seen."""
    driver = tree.add_compiler(K_COMPILERS[toolchain], K_UNNAMED)
    return reported(tree.configure(f"sushi_sycl_portable_devices(portable {tuned})\n"
                                   "report(portable ${portable})\n", driver,
                                   SUSHI_SYCL_TOOLCHAIN=toolchain))["portable"].split(";")


@pytest.mark.parametrize("tuned, portable", [
    ("", ["nvidia_gpu_sm_75-generic", "amd_gpu_gfx10-1-generic", "amd_gpu_gfx11-generic",
          "spir64"]),
    ("nvidia_gpu_sm_80 amd_gpu_gfx1012",
     ["nvidia_gpu_sm_75-generic", "amd_gpu_gfx10-1-generic", "amd_gpu_gfx11-generic", "spir64"]),
    ("nvidia_gpu_sm_75 nvidia_gpu_sm_80 spir64",
     ["amd_gpu_gfx10-1-generic", "amd_gpu_gfx11-generic"]),
], ids=["nothing_tuned", "newer_card_tuned", "oldest_card_tuned"])
def test_sushisycl_reaches_the_other_cards_by_their_families(tree, tuned, portable):
    """The images of a tuned card hold its PTX, so the oldest one leaves nothing to add."""
    assert _portable(tree, "sushisycl", tuned) == portable


@pytest.mark.parametrize("toolchain", ["intel-llvm", "oneapi"])
def test_dpcpp_reaches_each_radeon_its_compiler_names(tree, toolchain):
    """Code of one Radeon runs on that card alone, and a name the driver refuses ends the build."""
    driver = tree.add_compiler(K_COMPILERS[toolchain], ("gfx1201",))
    result = tree.configure("sushi_sycl_portable_devices(portable amd_gpu_gfx1030)\n"
                            "report(portable ${portable})\n", driver,
                            SUSHI_SYCL_TOOLCHAIN=toolchain)
    portable = reported(result)["portable"].split(";")

    assert portable[:2] == ["spir64", "nvidia_gpu_sm_75"]
    assert {"amd_gpu_gfx1010", "amd_gpu_gfx1200"} < set(portable)
    assert not {"amd_gpu_gfx1030", "amd_gpu_gfx1201"} & set(portable)
    assert "this compiler has no name for amd_gpu_gfx1201" in said(result)


def test_adaptivecpp_reaches_every_gpu_with_its_one_image(tree):
    """`generic` is finished on the machine that runs it."""
    assert _portable(tree, "adaptivecpp") == ["cpu"]


def test_sushisycl_compiles_for_the_families_it_names(tree):
    """What sushi_sycl_portable_devices() answers is what sushi_sycl_spell_devices() takes."""
    assert _spelled(tree, "sushisycl", "amd_gpu_gfx10-1-generic nvidia_gpu_sm_75-generic") == (
        "amd_gpu_gfx10-1-generic;nvidia_gpu_sm_75-generic;host")
