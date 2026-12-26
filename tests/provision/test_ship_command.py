# test_ship_command.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for the shared ship command of a CLI whose repository makes programs."""

from __future__ import annotations

import pytest

from sushicore.provision.ship_command import register_ship_command

from .packing_fakes import built_tree, run_packing


@pytest.mark.medium
def test_ship_installs_the_release_tree(tmp_path):
    tree = built_tree(tmp_path / "lib", "build/default-release")
    code, command, _ = run_packing(
        register_ship_command, tmp_path / "lib", ["ship", "--no-archive"])
    assert (code, command[:3]) == (0, ["/c/cmake", "--install", str(tree)])
