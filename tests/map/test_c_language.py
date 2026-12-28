# test_c_language.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests how C, C++ and shader files are read."""

from __future__ import annotations

import pytest

from sushicore.map.c_language import CLanguage


pytestmark = pytest.mark.small


@pytest.mark.parametrize(("path", "reads"), [
    ("a/x.cpp", True), ("a/x.hpp", True), ("a/x.comp", True), ("a/x.py", False), ("a/x.md", False),
])
def test_reads_sources_headers_and_shaders(path, reads):
    """Takes a file by its suffix."""
    assert CLanguage((), {}).reads(path) is reads


def test_brief_of_returns_the_first_brief():
    """Reads the @brief line without the end of the comment, and nothing where there is none."""
    language = CLanguage((), {})
    assert language.brief_of("/** @brief Names an entity. */\n// @brief Later.") == "Names an entity."
    assert language.brief_of("int x;") == ""


def test_includes_of_never_names_a_file_of_another_language():
    """Resolves an include to a header and leaves out one that only a page answers."""
    language = CLanguage(["a/x.hpp", "a/notes.md"], {})
    found = language.includes_of("a/m.cpp", '#include "x.hpp"\n#include "notes.md"\n')
    assert [include.target for include in found] == ["a/x.hpp"]
