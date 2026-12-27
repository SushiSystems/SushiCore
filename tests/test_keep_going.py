# test_keep_going.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""What a build of a real Ninja tree still makes after one step failed."""

import shutil
import subprocess
from pathlib import Path

import pytest

from sushicore.cmake_driver import CMakeDriver
from sushicore.config_base import ToolConfig
from sushicore.console_memory import RecordingConsole
from sushicore.keep_going import keep_going_arguments
from sushicore.proc import Runner

#: One step that fails, one that needs it, and one that needs nothing and runs after both in one job.
K_PROJECT = """cmake_minimum_required(VERSION 3.29)
project(tree NONE)
add_custom_command(OUTPUT broken COMMAND ${CMAKE_COMMAND} -E false)
add_custom_command(OUTPUT needs_broken COMMAND ${CMAKE_COMMAND} -E touch needs_broken DEPENDS broken)
add_custom_command(OUTPUT alone COMMAND ${CMAKE_COMMAND} -E touch alone)
add_custom_target(first ALL DEPENDS needs_broken)
add_custom_target(second ALL DEPENDS alone)
"""

#: Seconds the configure may take.
K_CMAKE_SECONDS = 60


@pytest.fixture
def tree(tmp_path) -> Path:
    """Returns the configured, unbuilt Ninja tree of K_PROJECT, or skips without Ninja."""
    cmake, ninja = shutil.which("cmake"), shutil.which("ninja")
    if cmake is None or ninja is None:
        pytest.skip("no cmake or no ninja on the search path")
    source, tree = tmp_path / "source", tmp_path / "tree"
    source.mkdir()
    (source / "CMakeLists.txt").write_text(K_PROJECT, encoding="utf-8")
    subprocess.run([cmake, "-S", str(source), "-B", str(tree), "-G", "Ninja",
                    f"-DCMAKE_MAKE_PROGRAM={ninja}"],
                   capture_output=True, check=True, timeout=K_CMAKE_SECONDS)
    return tree


@pytest.mark.medium
def test_a_build_that_keeps_going_makes_what_does_not_need_the_failed_step_and_still_fails(tree):
    console = RecordingConsole()
    code = CMakeDriver(console, Runner(console, "st")).compile(
        ToolConfig(), tree, tree, None, jobs=1, keep_going=True)
    assert code != 0
    assert ((tree / "alone").exists(), (tree / "needs_broken").exists()) == (True, False)


@pytest.mark.small
@pytest.mark.parametrize(("generator", "arguments"), [
    ("Ninja", ("-k", "0")),
    ("Ninja Multi-Config", ("-k", "0")),
    ("Unix Makefiles", ("-k",)),
    ("Visual Studio 17 2022", ()),
    (None, ()),
])
def test_each_generator_gives_the_arguments_of_its_build_program(generator, arguments):
    assert keep_going_arguments(generator) == arguments
