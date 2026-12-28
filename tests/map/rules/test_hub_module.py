# test_hub_module.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the rule for modules between everything."""

from __future__ import annotations

import pytest

from sushicore.map.rules.hub_module import HubModuleRule

from .rule_sample import found, library


pytestmark = pytest.mark.small


def _star(users: int, needs: int) -> dict[str, str]:
    """Returns a module `hub` with a number of *users* and of *needs*."""
    contents = library("hub") | {
        "modules/hub/hub.hpp": "".join(f'#include "n{i}.hpp"\n' for i in range(needs))
    }
    for i in range(users):
        contents |= library(f"u{i}") | {f"modules/u{i}/u{i}.cpp": '#include "hub.hpp"\n'}
    for i in range(needs):
        contents |= library(f"n{i}") | {f"modules/n{i}/n{i}.hpp": "\n"}
    return contents


def test_hub_module_reports_a_module_used_by_many_that_uses_many():
    """Reports the module in the middle of a star with its two counts."""
    (finding,) = found(HubModuleRule(), _star(6, 5))
    assert finding.message == "hub: 6 modules use it, it uses 5"


def test_hub_module_leaves_out_a_base_that_uses_little():
    """Reports nothing for a module many use that needs one other."""
    assert found(HubModuleRule(), _star(8, 1)) == []
