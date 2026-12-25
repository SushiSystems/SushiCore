# test_ninja_dry_run.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""What a dry run of a real Ninja tree says is left to build."""

import shutil
import subprocess
from pathlib import Path

import pytest

from sushicore.cmake_driver import CMakeDriver
from sushicore.config_base import ToolConfig
from sushicore.console_memory import RecordingConsole
from sushicore.ninja_dry_run import work_left
from sushicore.proc import Runner

#: A project with a glob CMake checks in every build, a copy that runs in every build and one real step.
K_PROJECT = """cmake_minimum_required(VERSION 3.29)
project(tree NONE)
file(GLOB sources CONFIGURE_DEPENDS "${CMAKE_SOURCE_DIR}/*.txt")
add_custom_target(stage ALL COMMAND ${CMAKE_COMMAND} -E echo staged COMMENT "Staging the libraries")
add_custom_command(OUTPUT made COMMAND ${CMAKE_COMMAND} -E touch made
    DEPENDS "${CMAKE_SOURCE_DIR}/input.txt" COMMENT "Making it")
add_custom_target(product ALL DEPENDS made)
add_dependencies(product stage)
"""

#: Seconds one CMake call may take.
K_CMAKE_SECONDS = 60


@pytest.fixture
def tree(tmp_path) -> Path:
    """Returns the finished Ninja tree of K_PROJECT, or skips without Ninja."""
    cmake, ninja = shutil.which("cmake"), shutil.which("ninja")
    if cmake is None or ninja is None:
        pytest.skip("no cmake or no ninja on the search path")
    source, tree = tmp_path / "source", tmp_path / "tree"
    source.mkdir()
    (source / "CMakeLists.txt").write_text(K_PROJECT, encoding="utf-8")
    (source / "input.txt").write_text("", encoding="utf-8")
    for command in (["-S", str(source), "-B", str(tree), "-G", "Ninja", f"-DCMAKE_MAKE_PROGRAM={ninja}"],
                    ["--build", str(tree)]):
        subprocess.run([cmake, *command], capture_output=True, check=True, timeout=K_CMAKE_SECONDS)
    return tree


@pytest.mark.medium
def test_a_finished_tree_is_current_beside_a_glob_and_a_step_that_runs_in_every_build(tree):
    """The two hid each other: the glob read as current in any state, and the step never did."""
    console = RecordingConsole()
    assert CMakeDriver(console, Runner(console, "st")).tree_is_current(ToolConfig(), tree) is True


@pytest.mark.medium
def test_a_tree_that_lost_an_output_is_not_current_and_the_line_names_it(tree):
    """A dry run of a tree with a glob ended before it saw the change."""
    (tree / "made").unlink()
    console = RecordingConsole()
    assert CMakeDriver(console, Runner(console, "st")).tree_is_current(ToolConfig(), tree) is False
    assert any("made" in text for text in console.texts("info"))


@pytest.mark.small
@pytest.mark.parametrize("stdout, stderr, expected", [
    ("ninja: no work to do.", "", None),
    ("[1/1] Staging", "ninja explain: output tests/CMakeFiles/stage doesn't exist", None),
    ("[1/1] Staging", "ninja explain: output tests\\CMakeFiles\\stage-Debug doesn't exist", None),
    ("[1/1] Compiling", "ninja explain: output CMakeFiles/a.dir/a.o doesn't exist",
     "1 step(s) left: output CMakeFiles/a.dir/a.o doesn't exist"),
    ("[1/2] Staging\n[2/2] Compiling",
     "ninja explain: output CMakeFiles/stage doesn't exist\nninja explain: /tmp/header.h is dirty",
     "1 step(s) left: /tmp/header.h is dirty"),
    ("[1/2] Staging\n[2/2] Compiling", "ninja explain: output CMakeFiles/stage doesn't exist",
     "1 step(s) left: [2/2] Compiling"),
    ("", "", "Ninja listed no step"),
])
def test_the_reason_of_the_first_real_step_is_what_is_left(stdout, stderr, expected):
    assert work_left(stdout, stderr) == expected
