# test_module_cycle.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the rule for modules that include each other."""

from __future__ import annotations

import pytest

from sushicore.map.rules.module_cycle import ModuleCycleRule

from .rule_sample import found, library


pytestmark = pytest.mark.small


def _pair(second: str) -> dict[str, str]:
    """Returns a module `a` and one in the folder *second*, each including the other."""
    return {
        **library("a"), f"{second}/CMakeLists.txt": "acme_add_module(NAME b)\n",
        "modules/a/a.hpp": '#include "b.hpp"\n', f"{second}/b.hpp": '#include "a.hpp"\n',
    }


def test_module_cycle_names_both_modules_and_the_lines_that_close_it():
    """Reports two modules that include each other once, with both includes."""
    (finding,) = found(ModuleCycleRule(), _pair("modules/b"))
    assert finding.modules == ("modules/a", "modules/b")
    assert [str(line) for line in finding.where] == ["modules/a/a.hpp:1", "modules/b/b.hpp:1"]


def test_module_cycle_leaves_out_a_module_inside_the_other():
    """Reports nothing for a module and a part of it that include each other."""
    assert found(ModuleCycleRule(), _pair("modules/a/b")) == []
