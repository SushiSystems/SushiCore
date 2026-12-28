# test_header_cycle.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the rule for files that include each other."""

from __future__ import annotations

import pytest

from sushicore.map.rules.header_cycle import HeaderCycleRule

from .rule_sample import found, library


pytestmark = pytest.mark.small


def test_header_cycle_is_found_inside_one_module():
    """Reports two headers of one module that include each other."""
    contents = {
        **library("a"),
        "modules/a/x.hpp": '#include "y.hpp"\n',
        "modules/a/y.hpp": '\n#include "x.hpp"\n',
    }
    (finding,) = found(HeaderCycleRule(), contents)
    assert finding.modules == ("modules/a",)
    assert [str(line) for line in finding.where] == ["modules/a/x.hpp:1", "modules/a/y.hpp:2"]


def test_header_cycle_is_not_a_chain():
    """Reports nothing when the includes lead one way."""
    contents = {**library("a"), "modules/a/x.hpp": '#include "y.hpp"\n', "modules/a/y.hpp": "\n"}
    assert found(HeaderCycleRule(), contents) == []


def test_header_cycle_leaves_out_one_closed_below_the_code_of_a_header():
    """Reports nothing where a header includes its user only after what the user needs of it."""
    contents = {
        **library("a"),
        "modules/a/x.hpp": '#include "y.hpp"\nstruct X { Y* y; };\n',
        "modules/a/y.hpp": 'struct X;\nstruct Y { X* x; };\n#include "x.hpp"\n',
    }
    assert found(HeaderCycleRule(), contents) == []
