# test_private_reach.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the rule for includes of another module's private header."""

from __future__ import annotations

import pytest

from sushicore.map.rules.private_reach import PrivateReachRule

from .rule_sample import found, library


pytestmark = pytest.mark.small


def _contents(folder: str) -> dict[str, str]:
    """Returns `a`, which includes a header `b` keeps in *folder* beside one it publishes."""
    return {**library("a", "b"), **library("b"), "modules/b/include/b/b.hpp": "\n",
            "modules/a/a.cpp": '#include "secret.hpp"\n', f"modules/b/{folder}/secret.hpp": "\n"}


def test_private_reach_reports_a_header_below_source():
    """Reports the include of a header the other module keeps in its source folder."""
    (finding,) = found(PrivateReachRule(), _contents("source"))
    assert finding.modules == ("modules/a", "modules/b")
    assert finding.message == "a -> b, 1 include"


def test_private_reach_allows_a_detail_folder_below_include():
    """Reports nothing for a published header, whatever its folder is called."""
    assert found(PrivateReachRule(), _contents("include/b/detail")) == []


def test_private_reach_allows_a_module_that_publishes_no_include_folder():
    """Reports nothing where no folder tells the public headers from the private ones."""
    contents = _contents("source")
    del contents["modules/b/include/b/b.hpp"]
    assert found(PrivateReachRule(), contents) == []


def test_private_reach_allows_a_module_inside_the_other():
    """Reports nothing for a part of a module that reads the module's own source folder."""
    contents = {**library("b"), **library("a", "b", "modules/b"),
                "modules/b/include/b/b.hpp": "\n", "modules/b/source/secret.hpp": "\n",
                "modules/b/a/a.cpp": '#include "secret.hpp"\n'}
    assert found(PrivateReachRule(), contents) == []


def test_private_reach_allows_a_module_that_links_the_internal_target():
    """Reports nothing where the build file declares the access to the private side."""
    contents = _contents("source")
    contents["modules/b/CMakeLists.txt"] += "acme_add_module_internals(b)\n"
    contents["modules/a/CMakeLists.txt"] = (
        "add_executable(a a.cpp)\ntarget_link_libraries(a PRIVATE acme_b_internal)\n"
    )
    assert found(PrivateReachRule(), contents) == []
