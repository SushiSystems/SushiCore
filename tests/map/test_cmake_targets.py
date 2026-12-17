# test_cmake_targets.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which targets and dependencies are read from a CMakeLists.txt."""

from __future__ import annotations

import pytest

from sushicore.map.cmake_targets import CMakeTargetReader
from sushicore.map.model import ModuleKind


pytestmark = pytest.mark.small


def _links(text: str, path: str = "modules/a/CMakeLists.txt") -> list[tuple[str, str, bool]]:
    """Returns the dependencies declared in *text* as owner, wanted name and visibility."""
    read = CMakeTargetReader().read(path, text)
    return [(link.owner, link.wanted, link.public) for link in read.links]


def test_reader_reads_plain_targets_with_the_visibility_of_each_link():
    """Splits a target_link_libraries call at its PUBLIC and PRIVATE words."""
    text = "add_library(a a.cpp)\ntarget_link_libraries(a PUBLIC core PRIVATE log)\n"
    assert _links(text) == [("a", "core", True), ("a", "log", False)]


def test_reader_records_an_alias_instead_of_a_target():
    """Keeps an ALIAS as a second name of its target."""
    read = CMakeTargetReader().read("a/CMakeLists.txt", "add_library(Ns::a ALIAS a)\n")
    assert read.targets == () and read.aliases == {"Ns::a": "a"}


def test_reader_leaves_out_imported_targets():
    """Declares nothing for a library that is found rather than built."""
    read = CMakeTargetReader().read("a/CMakeLists.txt", "add_library(z IMPORTED INTERFACE)\n")
    assert read.targets == ()


def test_reader_reads_a_wrapper_module_with_public_and_private_depends():
    """Reads the name and both dependency lists of a `<prefix>_add_module` call."""
    text = "acme_add_module(NAME frame SOURCES f.cpp PUBLIC_DEPENDS core scene PRIVATE_DEPENDS log)\n"
    assert _links(text) == [("frame", "core", True), ("frame", "scene", True), ("frame", "log", False)]


def test_reader_answers_to_the_prefixed_name_of_a_wrapper_module():
    """Gives a wrapper module the target name the wrapper creates."""
    read = CMakeTargetReader().read("m/CMakeLists.txt", "acme_add_module(NAME frame SOURCES f.cpp)\n")
    assert read.aliases == {"acme_frame": "frame"}


def test_reader_does_not_read_sources_as_dependencies():
    """Stops collecting names at a keyword that is not a dependency keyword."""
    text = "acme_add_module(NAME a DEPENDS core SOURCES one.cpp two.cpp)\n"
    assert _links(text) == [("a", "core", True)]


def test_reader_marks_a_test_program_named_by_its_first_argument():
    """Reads `<prefix>_add_test_program(name ... LINK ...)` as a test target."""
    text = "acme_add_test_program(frame SOURCES t.cpp LINK acme_frame)\n"
    read = CMakeTargetReader().read("tests/frame/CMakeLists.txt", text)
    assert [(t.name, t.short_name, t.kind) for t in read.targets] == [("frame (test)", "frame", ModuleKind.TEST)]


def test_reader_marks_an_executable_as_a_program():
    """Reads add_executable outside a tests folder as a program."""
    read = CMakeTargetReader().read("app/CMakeLists.txt", "add_executable(app main.cpp)\n")
    assert [t.kind for t in read.targets] == [ModuleKind.PROGRAM]


def test_reader_substitutes_a_variable_the_file_has_set():
    """Expands a list variable into the dependencies it holds."""
    text = "set(deps core log)\ntarget_link_libraries(a PRIVATE ${deps})\n"
    assert _links(text) == [("a", "core", False), ("a", "log", False)]


def test_reader_gives_a_link_to_every_target_of_a_foreach():
    """Reads a link made in a loop over a list once for each target in the list."""
    text = (
        "list(APPEND tools one two)\nforeach(t IN LISTS tools)\n"
        "  target_link_libraries(${t} PRIVATE core)\nendforeach()\n"
    )
    assert _links(text) == [("one", "core", False), ("two", "core", False)]


def test_reader_leaves_out_generator_expressions_and_unknown_variables():
    """Reports no dependency for a name only CMake itself could resolve."""
    text = "target_link_libraries(a PRIVATE $<LINK_ONLY:z> ${UNKNOWN} -pthread core)\n"
    assert _links(text) == [("a", "core", False)]
