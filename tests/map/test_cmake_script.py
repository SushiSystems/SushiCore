# test_cmake_script.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests how a CMake file is split into command calls."""

from __future__ import annotations

import pytest

from sushicore.map.cmake_script import CMakeScript


pytestmark = pytest.mark.small


def _calls(text: str) -> list[tuple[str, list[str], int]]:
    """Returns each call of *text* as its name, its argument texts and its line."""
    return [(c.name, [a.text for a in c.arguments], c.line) for c in CMakeScript(text).commands()]


def test_commands_carry_their_arguments_and_their_line():
    """Reads a call that spans lines and reports the line it starts on."""
    text = "\nTarget_Link_Libraries(app\n    PRIVATE core)\n"
    assert _calls(text) == [("target_link_libraries", ["app", "PRIVATE", "core"], 2)]


def test_commands_leave_out_line_and_bracket_comments():
    """Reads nothing from commented-out calls."""
    text = "# add_library(old)\n#[[ add_library(older)\nadd_library(oldest) ]]\nadd_library(new)\n"
    assert _calls(text) == [("add_library", ["new"], 4)]


def test_commands_unquote_quoted_and_bracket_arguments():
    """Returns the text inside quotes and inside a bracket argument."""
    assert _calls('set(a "b c" [[d e]])') == [("set", ["a", "b c", "d e"], 1)]


def test_commands_skip_the_bodies_of_functions_and_macros():
    """Reads only calls made at file scope, since a definition declares nothing by itself."""
    text = "function(f)\n  add_library(x)\nendfunction()\nmacro(m)\n  add_library(y)\nendmacro()\nadd_library(z)\n"
    assert _calls(text) == [("add_library", ["z"], 7)]


def test_commands_keep_the_words_inside_nested_parentheses():
    """Flattens a parenthesised condition into the arguments of its call."""
    assert _calls("if(A AND (B OR C))") == [("if", ["A", "AND", "B", "OR", "C"], 1)]
