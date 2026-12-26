# test_package_command.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for the shared package command of a CLI whose repository makes a library."""

from __future__ import annotations

import pytest

from sushicore.provision.package_command import register_package_command

from .packing_fakes import built_tree, run_packing


@pytest.mark.medium
def test_package_installs_the_release_tree(tmp_path):
    tree = built_tree(tmp_path / "lib", "build/default-release")
    code, command, _ = run_packing(
        register_package_command, tmp_path / "lib", ["package", "--no-archive"])
    assert (code, command[:3]) == (0, ["/c/cmake", "--install", str(tree)])
