# test_map_builder.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what a repository's CMake files and sources add up to."""

from __future__ import annotations

import pytest

from sushicore.map.map_builder import MapBuilder
from sushicore.map.model import Include, ModuleKind, RepositoryMap

from .sample_repository import MemoryRepositoryFiles, two_tier_sample


pytestmark = pytest.mark.small


def _build(contents: dict[str, str]) -> RepositoryMap:
    """Returns the map of a repository holding *contents*."""
    return MapBuilder(MemoryRepositoryFiles(contents), "sample").build()


def _pairs(contents: dict[str, str]) -> set[tuple[str, str]]:
    """Returns the declared dependencies of *contents* as pairs of module folders."""
    return {(link.source, link.target) for link in _build(contents).links}


def test_build_makes_one_module_of_each_folder_that_declares_a_target():
    """Keys a module by its folder and takes its kind from what it declares."""
    modules = _build(two_tier_sample()).modules
    assert {d: m.kind for d, m in modules.items()} == {
        "app": ModuleKind.PROGRAM,
        "modules/audio": ModuleKind.LIBRARY,
        "modules/core": ModuleKind.LIBRARY,
        "modules/scene": ModuleKind.LIBRARY,
    }


def test_build_names_a_folder_of_test_targets_as_tests():
    """Keeps a module and the tests named after it apart in every listing."""
    contents = {"tests/frame/CMakeLists.txt": "acme_add_test_program(frame SOURCES t.cpp)\n"}
    assert _build(contents).modules["tests/frame"].name == "frame tests"


def test_build_resolves_short_names_and_prefixed_names_to_folders():
    """Connects both the wrapper's short spelling and the target name it creates."""
    assert _pairs(two_tier_sample()) == {
        ("modules/scene", "modules/core"),
        ("modules/audio", "modules/core"),
        ("app", "modules/scene"),
    }


def test_build_resolves_a_name_qualified_by_its_tier():
    """Connects a dependency spelled as `tier/module`."""
    contents = {
        "modules/vision/detect/CMakeLists.txt": "acme_add_module(NAME detect SOURCES d.cpp)\n",
        "modules/vision/train/CMakeLists.txt": "acme_add_module(NAME train DEPENDS vision/detect)\n",
    }
    assert _pairs(contents) == {("modules/vision/train", "modules/vision/detect")}


def test_build_opens_up_an_umbrella_target_of_the_root_file():
    """Counts a link to a target of the root file as a link to what that target links."""
    contents = {
        "CMakeLists.txt": "add_library(all INTERFACE)\ntarget_link_libraries(all INTERFACE core)\n",
        "core/CMakeLists.txt": "add_library(core c.cpp)\n",
        "app/CMakeLists.txt": "add_executable(app m.cpp)\ntarget_link_libraries(app PRIVATE all)\n",
    }
    assert _pairs(contents) == {("app", "core")}


def test_build_gives_each_file_to_the_nearest_module_above_it():
    """Owns a header by its module and leaves a root file unowned."""
    owners = _build(two_tier_sample()).owners
    assert owners["modules/core/include/core/id.hpp"] == "modules/core"
    assert "CMakeLists.txt" not in owners


def test_build_reads_includes_briefs_and_documents():
    """Collects the file edges, the @brief lines and the text of the pages."""
    built = _build(two_tier_sample())
    assert Include("app/main.cpp", "modules/core/include/core/id.hpp", 2) in built.includes
    assert built.briefs == {"modules/core/include/core/id.hpp": "Names an entity."}
    assert built.documents == {"modules/core/README.md": "# core\n"}


def test_build_leaves_out_files_that_are_neither_code_nor_pages():
    """Keeps textures and other assets off the map."""
    built = _build({"assets/rock.png": "", "core/CMakeLists.txt": "add_library(core c.cpp)\n"})
    assert built.files == ("core/CMakeLists.txt",)
