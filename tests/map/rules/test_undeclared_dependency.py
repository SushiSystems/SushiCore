# test_undeclared_dependency.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the rule for includes no CMake line declares."""

from __future__ import annotations

import pytest

from sushicore.map.rules.undeclared_dependency import UndeclaredDependencyRule

from .rule_sample import found, library


pytestmark = pytest.mark.small


def _contents(needs: str) -> dict[str, str]:
    """Returns `a`, which declares *needs* and includes a header of `b`."""
    return {**library("a", needs), **library("b"), **library("c"),
            "modules/a/a.hpp": '#include "b.hpp"\n', "modules/b/b.hpp": "\n",
            "modules/c/c.hpp": "\n"}


def test_undeclared_dependency_points_at_the_include():
    """Reports a module that declares another dependency and not the one it includes."""
    (finding,) = found(UndeclaredDependencyRule(), _contents("c"))
    assert (finding.message, str(finding.where[0])) == ("a -> b", "modules/a/a.hpp:1")


def test_undeclared_dependency_leaves_out_a_module_with_no_readable_link():
    """Reports nothing for a module whose links a CMake function makes."""
    assert found(UndeclaredDependencyRule(), _contents("")) == []


def test_undeclared_dependency_leaves_out_a_user_of_a_library_that_shows_nothing():
    """Reports nothing where a linked library has neither code nor a link that can be read."""
    contents = _contents("c")
    del contents["modules/c/c.hpp"]
    assert found(UndeclaredDependencyRule(), contents) == []
