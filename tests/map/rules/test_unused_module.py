# test_unused_module.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the rule for libraries no shipped code uses."""

from __future__ import annotations

import pytest

from sushicore.map.rules.unused_module import UnusedModuleRule

from .rule_sample import found, library


pytestmark = pytest.mark.small


def _contents(user: str) -> dict[str, str]:
    """Returns a library `a` whose header the file *user* includes."""
    return {**library("a"), "modules/a/a.hpp": "\n", user: '#include "a.hpp"\n'}


def test_unused_module_reports_a_library_only_its_own_test_uses():
    """Reports a library whose one user is the test that mirrors it."""
    (finding,) = found(UnusedModuleRule(), _contents("tests/a/test_a.cpp"))
    assert finding.message == "a, 2 files: only its own tests use it"


def test_unused_module_leaves_out_a_helper_of_other_tests():
    """Reports nothing for a library the test of another module uses."""
    assert found(UnusedModuleRule(), _contents("tests/b/test_b.cpp")) == []


def test_unused_module_leaves_out_what_shipped_code_includes():
    """Reports nothing for a library a file outside every module includes."""
    assert found(UnusedModuleRule(), _contents("app/main.cpp")) == []


def test_unused_module_leaves_out_what_the_root_target_links():
    """Reports nothing for a library the root CMakeLists.txt hands out."""
    contents = {
        **library("a"),
        "CMakeLists.txt": "add_library(all INTERFACE)\ntarget_link_libraries(all INTERFACE a)\n",
    }
    assert found(UnusedModuleRule(), contents) == []
