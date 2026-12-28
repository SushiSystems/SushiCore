# test_link_resolver.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests how the names CMake files link by resolve to the module folders they stand for."""

from __future__ import annotations

import posixpath

import pytest

from sushicore.map.cmake_targets import CMakeTargetReader
from sushicore.map.link_resolver import LinkResolver


pytestmark = pytest.mark.small


def _resolver(files: dict[str, str]) -> LinkResolver:
    """Returns the resolver of a repository whose CMakeLists.txt files are *files*, by folder."""
    reader = CMakeTargetReader()
    declarations = [reader.read(f"{folder}/CMakeLists.txt", text) for folder, text in files.items()]
    modules = {posixpath.dirname(t.where.path) for d in declarations for t in d.targets}
    return LinkResolver(declarations, modules)


def _links(files: dict[str, str]) -> set[tuple[str, str, bool]]:
    """Returns the resolved links as source folder, target folder and whether the line names it."""
    return {(link.source, link.target, link.direct) for link in _resolver(files).links()}


def test_links_marks_a_named_module_as_direct():
    """Resolves a link to a module's target as a dependency the line itself declares."""
    files = {
        "core": "add_library(core core.cpp)\n",
        "app": "add_executable(app main.cpp)\ntarget_link_libraries(app PRIVATE core)\n",
    }
    assert _links(files) == {("app", "core", True)}


def test_links_opens_the_internal_target_into_the_module_and_what_it_links():
    """Gives the module and its private dependencies as received: the line names neither."""
    files = {
        "device": "acme_add_module(NAME device SOURCES d.cpp)\n",
        "render": "acme_add_module(NAME render SOURCES r.cpp PRIVATE_DEPENDS device)\n"
                  "acme_add_module_internals(render)\n",
        "probe": "add_executable(probe main.cpp)\ntarget_link_libraries(probe PRIVATE acme_render_internal)\n",
    }
    assert _links(files) == {
        ("render", "device", True), ("probe", "render", False), ("probe", "device", False),
    }


def _sdk() -> dict[str, str]:
    """Returns a repository where `simulation` declares a header bundle over two other modules."""
    return {
        "core": "add_library(core core.cpp)\n",
        "behavior": "add_library(behavior b.cpp)\n",
        "simulation": (
            "add_library(simulation s.cpp)\n"
            "add_library(sdk INTERFACE)\n"
            'target_include_directories(sdk INTERFACE "${CMAKE_SOURCE_DIR}/behavior/include")\n'
            "target_link_libraries(sdk INTERFACE $<COMPILE_ONLY:core>)\n"
        ),
        "addon": "add_library(addon a.cpp)\ntarget_link_libraries(addon PRIVATE sdk)\n",
    }


def test_links_opens_a_header_bundle_into_the_modules_it_hands_on():
    """Gives a consumer the exported modules, the bundle's own links and its folder, all as received."""
    assert _links(_sdk()) == {
        ("addon", "behavior", False), ("addon", "core", False), ("addon", "simulation", False),
    }


def test_links_does_not_charge_a_bundles_links_to_the_folder_that_declares_it():
    """Keeps `simulation` from depending on what only its bundle links."""
    assert not [link for link in _resolver(_sdk()).links() if link.source == "simulation"]


def test_links_gives_a_link_on_a_target_a_wrapper_made_to_the_folder_it_is_written_in():
    """Attributes a link whose owner no line declares to the module whose file makes it."""
    files = {
        "save": "add_library(save save.cpp)\n",
        "sample": "add_library(scene_lib scene.cpp)\nacme_add_sample(scene main.cpp)\n"
                  "target_link_libraries(scene PRIVATE save)\n",
    }
    assert _links(files) == {("sample", "save", True)}


def test_links_prefers_the_line_that_names_a_module_over_one_that_brings_it_along():
    """Keeps a dependency direct when the consumer also receives it through a bundle."""
    files = _sdk()
    files["addon"] = "add_library(addon a.cpp)\ntarget_link_libraries(addon PRIVATE sdk core)\n"
    assert ("addon", "core", True) in _links(files)


def test_packages_names_the_outside_packages_a_module_links_publicly():
    """Returns the namespace of each outside target a module hands to its consumers."""
    files = {
        "execution": "add_library(execution INTERFACE)\n"
                     "target_link_libraries(execution INTERFACE Runtime::Runtime)\n",
        "audio": "add_library(audio a.cpp)\ntarget_link_libraries(audio PRIVATE SDL2::SDL2)\n",
    }
    assert _resolver(files).packages() == {"execution": frozenset({"Runtime"})}


def test_opened_names_who_links_the_internal_target_of_a_module():
    """Pairs the probe with the module it opens, and not a user of the module's own target."""
    files = {
        "render": "acme_add_module(NAME render SOURCES r.cpp)\nacme_add_module_internals(render)\n",
        "probe": "add_executable(probe main.cpp)\n"
                 "target_link_libraries(probe PRIVATE acme_render_internal)\n",
        "app": "add_executable(app main.cpp)\ntarget_link_libraries(app PRIVATE render)\n",
    }
    assert _resolver(files).opened() == frozenset({("probe", "render")})
