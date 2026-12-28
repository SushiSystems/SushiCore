# test_test_only_header.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the rule for headers only tests include."""

from __future__ import annotations

import pytest

from sushicore.map.rules.test_only_header import TestOnlyHeaderRule

from .rule_sample import found, library


pytestmark = pytest.mark.small


def _contents(user: str) -> dict[str, str]:
    """Returns `a`, whose first header `b` includes and whose second one *user* includes."""
    return {**library("a"), **library("b", "a"), "modules/a/a.hpp": "\n",
            "modules/b/b.cpp": '#include "a.hpp"\n',
            "modules/a/extra.hpp": "\n", user: '#include "extra.hpp"\n'}


def test_test_only_header_reports_a_header_its_own_test_and_source_include():
    """Reports the header that no shipped file but its own source includes."""
    contents = _contents("tests/a/test_extra.cpp") | {
        "modules/a/extra.cpp": '#include "extra.hpp"\n'
    }
    (finding,) = found(TestOnlyHeaderRule(), contents)
    assert [line.path for line in finding.where] == ["modules/a/extra.hpp"]


@pytest.mark.parametrize("user", ["modules/b/other.cpp", "tests/b/test_b.cpp"])
def test_test_only_header_leaves_out_what_others_include(user):
    """Reports nothing for a header another module or its test includes."""
    assert found(TestOnlyHeaderRule(), _contents(user)) == []
