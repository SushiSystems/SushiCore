# test_compiler_name.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the word a compiler has in the name of a build tree."""

from __future__ import annotations

import pytest

from sushicore.compiler_name import K_COMPILER_NAMES, compiler_name

pytestmark = pytest.mark.small


@pytest.mark.parametrize("compiler, word", [
    ("D:/llvm/bin/clang++.exe", "clang"),
    ("clang++-21", "clang"),
    ("clang-cl.exe", "clang"),
    ("/usr/bin/g++-13", "gcc"),
    ("x86_64-linux-gnu-g++", "gcc"),
    ("C:\\VS\\Hostx64\\x64\\cl.exe", "msvc"),
    ("/opt/intel/oneapi/bin/icpx", "icx"),
    ("icx-cl.exe", "icx"),
    ("/opt/zig/c++", "cxx"),
])
def test_a_compiler_is_named_by_the_file_name_of_its_program(compiler, word):
    assert compiler_name(compiler, resolve=lambda path: path) == word
    assert word in K_COMPILER_NAMES


def test_without_a_compiler_windows_builds_with_msvc():
    assert compiler_name("", is_windows=True) == "msvc"


@pytest.mark.parametrize("generator, is_windows, word", [
    ("", True, "msvc"), ("Visual Studio 18 2026", True, "msvc"),
    ("Ninja", True, "clang"), ("", False, "clang")])
def test_visual_studio_builds_with_msvc_whatever_compiler_is_found(generator, is_windows, word):
    assert compiler_name("clang++", generator=generator, is_windows=is_windows) == word


@pytest.mark.parametrize("target, word", [
    ("/usr/bin/x86_64-linux-gnu-g++-13", "gcc"), ("/usr/lib/llvm-21/bin/clang", "clang")])
def test_without_a_compiler_another_system_builds_with_what_cxx_links_to(target, word):
    found = compiler_name("", is_windows=False, which=lambda name: f"/usr/bin/{name}",
                          resolve=lambda path: target if path == "/usr/bin/c++" else path)
    assert found == word


def test_a_system_without_any_compiler_has_a_word_too():
    assert compiler_name("", is_windows=False, which=lambda name: None) == "cxx"
