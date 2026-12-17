# test_dependency_analysis.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the questions the dependency map answers."""

from __future__ import annotations

import pytest

from sushicore.map.dependency_analysis import DependencyAnalysis
from sushicore.map.errors import AmbiguousModuleError, UnknownModuleError
from sushicore.map.map_builder import MapBuilder

from .sample_repository import MemoryRepositoryFiles, two_tier_sample


pytestmark = pytest.mark.small


def _analysis(contents: dict[str, str] | None = None) -> DependencyAnalysis:
    """Returns the analysis of *contents*, or of the two-tier sample."""
    files = MemoryRepositoryFiles(two_tier_sample() if contents is None else contents)
    return DependencyAnalysis(MapBuilder(files, "sample").build())


def test_dependents_lists_who_includes_a_module_before_who_only_links_it():
    """Orders the users of a module by how much of it they include."""
    users = _analysis().dependents("modules/core")
    assert [(r.source, r.includes) for r in users] == [("app", 1), ("modules/scene", 1), ("modules/audio", 0)]


def test_dependencies_says_where_the_first_include_is():
    """Points at the file and line that creates the dependency."""
    needs = {r.target: str(r.first_include) for r in _analysis().dependencies("app")}
    assert needs == {"modules/core": "app/main.cpp:2", "modules/scene": "app/main.cpp:1"}


def test_path_is_the_shortest_chain():
    """Returns the direct relation when a longer chain also exists."""
    chain = _analysis().path("app", "modules/core")
    assert [(r.source, r.target) for r in chain] == [("app", "modules/core")]


def test_path_is_empty_when_there_is_none():
    """Returns nothing for two modules that are not connected that way."""
    assert _analysis().path("modules/core", "app") == []


def test_detachment_leaves_out_the_modules_that_leave_together():
    """Counts only the users outside the set that would be unplugged."""
    holders = _analysis().detachment(["modules/core", "modules/scene"])
    assert {r.source for r in holders} == {"app", "modules/audio"}


def test_undeclared_accepts_a_dependency_reached_through_a_public_link():
    """Does not report app's include of core, which scene links publicly."""
    assert _analysis().undeclared() == []


def test_undeclared_reports_an_include_with_no_link_behind_it():
    """Reports the include once the public link that covered it is private."""
    contents = two_tier_sample()
    contents["modules/scene/CMakeLists.txt"] = "acme_add_module(NAME scene PRIVATE_DEPENDS core)\n"
    found = _analysis(contents).undeclared()
    assert [(r.source, r.target) for r in found] == [("app", "modules/core")]


def test_unused_reports_a_link_no_file_uses():
    """Reports audio's link to core, since no file of audio includes it."""
    assert [(r.source, r.target) for r in _analysis().unused()] == [("modules/audio", "modules/core")]


def test_unused_leaves_out_a_link_to_a_module_without_headers():
    """Says nothing about a dependency that could not show up as an include."""
    contents = {
        "a/CMakeLists.txt": "add_library(a a.cpp)\ntarget_link_libraries(a PRIVATE b)\n",
        "b/CMakeLists.txt": "add_library(b b.cpp)\n",
        "b/b.cpp": "",
    }
    assert _analysis(contents).unused() == []


def test_undeclared_and_unused_leave_out_test_programs():
    """Says nothing about a test program, whose links a project's own test macro may supply."""
    contents = two_tier_sample()
    contents["tests/audio/CMakeLists.txt"] = "acme_add_test_program(audio SOURCES t.cpp LINK core)\n"
    contents["tests/audio/t.cpp"] = "#include <scene/node.hpp>\n"
    analysis = _analysis(contents)
    assert analysis.undeclared() == []
    assert [r.source for r in analysis.unused()] == ["modules/audio"]


def test_cycles_finds_modules_that_include_each_other():
    """Groups two modules whose headers include one another."""
    contents = {
        "a/CMakeLists.txt": "add_library(a a.cpp)\n",
        "a/include/a/a.hpp": "#include <b/b.hpp>\n",
        "b/CMakeLists.txt": "add_library(b b.cpp)\n",
        "b/include/b/b.hpp": "#include <a/a.hpp>\n",
    }
    assert _analysis(contents).cycles() == [("a", "b")]


def test_cycles_is_empty_for_a_layered_graph():
    """Reports nothing when every include points one way."""
    assert _analysis().cycles() == []


def test_files_between_names_the_including_files():
    """Returns the files that would have to change to remove a relation."""
    analysis = _analysis()
    relation = analysis.dependencies("app")[0]
    assert analysis.files_between(relation) == frozenset({"app/main.cpp"})


@pytest.mark.parametrize("query", ["scene", "modules/scene", "modules\\scene"])
def test_find_answers_to_a_name_and_to_a_folder(query):
    """Finds one module by its name, its folder or its folder with Windows separators."""
    assert _analysis().find(query).directory == "modules/scene"


def test_find_suggests_close_names_when_nothing_matches():
    """Names the modules that contain the text that was asked for."""
    with pytest.raises(UnknownModuleError, match="Close names: scene"):
        _analysis().find("sce")


def test_find_lists_the_folders_when_a_name_is_shared():
    """Refuses to pick between two modules with one name."""
    contents = {
        "left/CMakeLists.txt": "acme_add_module(NAME twin SOURCES a.cpp)\n",
        "right/CMakeLists.txt": "acme_add_module(NAME twin SOURCES b.cpp)\n",
    }
    with pytest.raises(AmbiguousModuleError, match="left"):
        _analysis(contents).find("twin")
