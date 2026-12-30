# test_former_tree_catalog.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that the tables of the former tree names are read as the trees they stood for."""

from __future__ import annotations

import pytest

from sushicore.former_tree_catalog import former_catalog
from sushicore.tree_catalog import TreeKind
from sushicore.tree_variants import TreeVariants

pytestmark = pytest.mark.small


def test_a_table_of_sanitizers_gives_the_word_of_each():
    catalog = former_catalog({None: "default", "address": "asan"}, ("debug",), {}, {},
                             TreeVariants())
    assert catalog.select() == [TreeKind("debug"), TreeKind("debug", "asan")]


def test_a_type_that_named_a_folder_is_that_sanitizer_in_that_build_type():
    catalog = former_catalog({None: "default"}, ("debug",), {"tsan": "tsan-relwithdebinfo"}, {},
                             TreeVariants())
    assert catalog.select(types=("tsan",)) == [TreeKind("relwithdebinfo", "tsan")]


@pytest.mark.parametrize("folder, kind", [
    ("default-debug", TreeKind("debug")), ("sushisycl-debug", TreeKind("debug")),
    ("native-debug", TreeKind("debug", "", ("native",)))])
def test_a_type_that_named_trees_is_the_kind_of_each(folder, kind):
    catalog = former_catalog({}, (), {}, {"one": lambda root: [root / "build" / folder]},
                             TreeVariants())
    assert catalog.select(types=("one",)) == [kind]
