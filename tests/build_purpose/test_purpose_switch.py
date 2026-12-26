# test_purpose_switch.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""A build for any machine has a tree of its own, and so has each library package below it."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.build_purpose import Purpose, PurposeSwitch
from sushicore.errors import ConfigError
from sushicore.tree_variants import TreeVariants

pytestmark = pytest.mark.small

K_SWITCH = PurposeSwitch("SX_ANY_MACHINE", libraries=("sushiruntime",))
K_VARIANTS = TreeVariants((K_SWITCH.feature,))


@pytest.mark.parametrize(("purpose", "base", "folder"), [
    (Purpose.THIS_MACHINE, "default", "default-release"),
    (Purpose.ANY_MACHINE, "default", "any-machine-release"),
    (Purpose.ANY_MACHINE, "sushisycl", "sushisycl-any-machine-release"),
])
def test_a_tree_for_any_machine_says_so_in_its_name(purpose, base, folder):
    found = K_VARIANTS.directory(Path("repo"), base, "Release", K_SWITCH.words(purpose))
    assert found == Path("repo") / "build" / folder


@pytest.mark.parametrize(("purpose", "define"), [
    (Purpose.THIS_MACHINE, "SX_ANY_MACHINE=OFF"), (Purpose.ANY_MACHINE, "SX_ANY_MACHINE=ON"),
])
def test_the_project_hears_the_purpose_through_its_variable(purpose, define):
    assert K_VARIANTS.defines(K_SWITCH.words(purpose)) == [define]


def test_the_variable_is_set_by_the_option_alone():
    with pytest.raises(ConfigError, match="--runs-on any-machine"):
        K_VARIANTS.refuse_defines(["SX_ANY_MACHINE=ON"])


def test_a_package_for_this_machine_takes_no_argument():
    assert K_SWITCH.library_options(Purpose.THIS_MACHINE) == {}


def test_a_package_for_any_machine_is_built_for_any_machine():
    assert K_SWITCH.library_options(Purpose.ANY_MACHINE) == {
        "sushiruntime": ("--runs-on", "any-machine")}
