# test_script_variables.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which values a variable holds over the branches of a CMake condition."""

from __future__ import annotations

import pytest

from sushicore.map.script_variables import ScriptVariables


pytestmark = pytest.mark.small


def test_append_in_a_later_branch_keeps_what_the_earlier_one_set():
    """Adds to the values of both branches."""
    variables = ScriptVariables()
    variables.open_condition()
    variables.assign("D", ["opus"])
    variables.next_branch()
    variables.assign("D", ["core"])
    variables.append("D", ["log"])
    variables.close_condition()
    assert variables.values == {"D": ["opus", "core", "log"]}


def test_a_value_both_branches_give_is_held_once():
    """Names a dependency once when every branch declares it."""
    variables = ScriptVariables()
    variables.open_condition()
    variables.assign("D", ["core"])
    variables.next_branch()
    variables.assign("D", ["core", "log"])
    assert variables.values == {"D": ["core", "log"]}


def test_a_branch_closed_without_an_open_condition_changes_nothing():
    """Reads a script whose `endif` has no `if` in it."""
    variables = ScriptVariables()
    variables.assign("D", ["core"])
    variables.next_branch()
    variables.close_condition()
    assert variables.values == {"D": ["core"]}
