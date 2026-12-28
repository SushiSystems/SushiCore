# test_python_language.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests when and how Python files are read."""

from __future__ import annotations

import pytest

from sushicore.map.model import Location, Module, ModuleKind
from sushicore.map.python_language import PythonLanguage


pytestmark = pytest.mark.small

K_PATHS = ("app/__init__.py", "app/core.py", "app/view.py")


def _declared(kind: ModuleKind) -> dict[str, Module]:
    """Returns one CMake module of *kind*."""
    return {"m": Module("m", "m", kind, ("m",), Location("m/CMakeLists.txt", 1))}


@pytest.mark.parametrize(("declared", "modules", "edges"), [
    ({}, ["app"], 1), (_declared(ModuleKind.TEST), ["app"], 1), (_declared(ModuleKind.LIBRARY), [], 0),
], ids=["no CMake", "CMake for tests alone", "a built library"])
def test_packages_are_modules_only_where_cmake_ships_nothing(declared, modules, edges):
    """Gives no module and no edge for the scripts of a repository that builds a library."""
    language = PythonLanguage(K_PATHS, declared)
    assert list(language.modules()) == modules
    assert len(language.includes_of("app/view.py", "from . import core\n")) == edges


def test_brief_of_returns_the_first_line_of_the_docstring_below_the_licence():
    """Reads past the comment lines, and nothing from a file that opens with code."""
    language = PythonLanguage((), {})
    assert language.brief_of('# a.py\n# Licence\n"""Draws a page.\n\nMore."""\n') == "Draws a page."
    assert language.brief_of('import os\n"""Text."""\n') == ""
