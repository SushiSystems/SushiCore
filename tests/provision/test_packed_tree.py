# test_packed_tree.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The tree a packing command takes follows what it packs for, and its remedy names that build."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.build_purpose import Purpose, PurposeSwitch
from sushicore.provision.packed_tree import PackedTree
from sushicore.provision.ship_command import register_ship_command

from .packing_fakes import ShipSettings, built_tree, run_packing

K_ROOT = Path("repo")
K_SWITCH = PurposeSwitch("SX_ANY_MACHINE")


@pytest.mark.small
def test_a_cli_without_a_switch_packs_the_one_tree_it_builds():
    tree, cfg, purpose = PackedTree(), ShipSettings(), Purpose.THIS_MACHINE
    assert tree.folder(K_ROOT, cfg, "Release", purpose) == K_ROOT / "build" / "default-release"
    assert tree.build_command("sl", "Release", purpose) == "sl build --type release"


@pytest.mark.small
@pytest.mark.parametrize(("tree", "folder"), [
    (PackedTree(K_SWITCH, compiler=lambda cfg: cfg.toolchain), "sushisycl-release-any-machine"),
    (PackedTree(K_SWITCH, name=lambda cfg: cfg.toolchain), "sushisycl-any-machine-release"),
])
def test_the_tree_is_the_one_build_makes_with_the_settings(tree, folder):
    """Check a CLI that gives its compiler, and one of an earlier release that gives a name."""
    found = tree.folder(K_ROOT, ShipSettings(toolchain="sushisycl"), "Release",
                        Purpose.ANY_MACHINE)
    assert found == K_ROOT / "build" / folder


def _ship(root, *arguments):
    """Runs ``ship`` of a CLI with a switch over *root*."""
    return run_packing(register_ship_command, root, ["ship", *arguments],
                       ShipSettings(platform="linux", cmake_exe="/c/cmake"), K_SWITCH)


@pytest.mark.medium
@pytest.mark.parametrize(("arguments", "folder"), [
    ((), "any-machine-release"), (("--runs-on", "this-machine"), "default-release")])
def test_the_command_installs_the_tree_of_its_purpose(tmp_path, arguments, folder):
    tree = built_tree(tmp_path / "app", f"build/{folder}")
    code, command, _ = _ship(tmp_path / "app", "--no-archive", *arguments)
    assert (code, command[:3]) == (0, ["/c/cmake", "--install", str(tree)])


@pytest.mark.medium
def test_the_command_names_the_build_that_makes_the_missing_tree(tmp_path):
    (tmp_path / "app").mkdir()
    code, _, errors = _ship(tmp_path / "app")
    assert code == 1
    assert errors.endswith("run sl build --type release --runs-on any-machine first.")


@pytest.mark.medium
def test_a_cli_without_a_switch_shows_no_option(tmp_path):
    code, _, _ = run_packing(register_ship_command, tmp_path, ["ship", "--runs-on", "any-machine"])
    assert code == 2
