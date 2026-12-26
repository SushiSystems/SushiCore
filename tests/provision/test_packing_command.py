# test_packing_command.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for the command behind every word a CLI packs a tree with."""

from __future__ import annotations

from functools import partial

import pytest

from sushicore.provision.packing_command import PackingVerb, register_packing_command

from .packing_fakes import built_tree, run_packing

pytestmark = pytest.mark.medium

#: A word of the test's own, over the tree of a build type no shared word takes.
K_WRAP = PackingVerb(name="wrap", summary="Wrap the tree.", build_type="MinSizeRel")


def _wrap(root, *arguments):
    """Runs ``wrap`` with *arguments* over *root*; returns exit code, first command and errors."""
    return run_packing(partial(_register, K_WRAP), root, ["wrap", *arguments])


def _register(verb, app, module, runner):
    """Adds *verb* to *app*."""
    register_packing_command(app, module, verb, runner)


def test_the_command_installs_the_default_tree_of_the_words_build_type(tmp_path):
    tree = built_tree(tmp_path / "lib", "build/default-minsizerel")
    code, command, _ = _wrap(tmp_path / "lib", "--no-archive")
    assert (code, command[:3]) == (0, ["/c/cmake", "--install", str(tree)])


def test_the_command_installs_to_the_default_prefix(tmp_path):
    root = tmp_path / "lib"
    built_tree(root, "build/default-minsizerel")
    _, command, _ = _wrap(root, "--no-archive")
    assert str((root / "build" / "dist").resolve()) in command


def test_the_command_installs_the_tree_it_is_told_to(tmp_path):
    root = tmp_path / "lib"
    tree = built_tree(root, "build/pkg-x")
    code, command, _ = _wrap(root, "--no-archive", "--build-dir", "build/pkg-x")
    assert (code, command[:3]) == (0, ["/c/cmake", "--install", str(tree)])


def test_the_command_names_the_build_that_makes_a_missing_default_tree(tmp_path):
    (tmp_path / "lib").mkdir()
    code, command, errors = _wrap(tmp_path / "lib")
    assert (code, command) == (1, [])
    assert errors.endswith("run sl build --type minsizerel first.")


def test_the_command_names_no_build_for_a_missing_tree_it_was_told_to_take(tmp_path):
    (tmp_path / "lib").mkdir()
    code, _, errors = _wrap(tmp_path / "lib", "--build-dir", "build/pkg-x")
    assert code == 1
    assert errors.endswith("holds no configured build; build it first.")
