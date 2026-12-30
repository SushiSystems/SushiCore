# test_tree_catalog.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which kinds of tree the options of `clean` select."""

from __future__ import annotations

import pytest

from sushicore.tree_catalog import TreeCatalog, TreeKind
from sushicore.tree_variants import TreeFeature, TreeVariants

pytestmark = pytest.mark.small

K_CATALOG = TreeCatalog(TreeCatalog.of_build_types(("debug", "release")),
                        {"address": "asan"}, TreeVariants((TreeFeature("distributed", "SX_D"),)))
K_SANITIZER_TYPE = TreeCatalog({"debug": (TreeKind("debug"),),
                                "asan": (TreeKind("release", "asan"),)},
                               variants=TreeVariants((TreeFeature("distributed", "SX_D"),)))
K_NATIVE = TreeCatalog({"native": (TreeKind("debug", features=("native",)),
                                   TreeKind("release", features=("native",)))})


@pytest.mark.parametrize("catalog, options, kinds", [
    (K_CATALOG, {"types": ("debug",)}, [TreeKind("debug")]),
    (K_CATALOG, {"sanitizers": ("address",)},
     [TreeKind("debug", "asan"), TreeKind("release", "asan")]),
    (K_CATALOG, {"types": ("debug",), "sanitizers": ("address",)}, [TreeKind("debug", "asan")]),
    (K_CATALOG, {"features": ("distributed",)},
     [TreeKind("debug", "", ("distributed",)), TreeKind("release", "", ("distributed",))]),
    (K_CATALOG, {"sanitizers": ("address",), "types": ("release",), "features": ("distributed",)},
     [TreeKind("release", "asan", ("distributed",))]),
    (K_SANITIZER_TYPE, {"types": ("asan",), "features": ("distributed",)},
     [TreeKind("release", "asan", ("distributed",))]),
    (K_SANITIZER_TYPE, {"features": ("distributed",)}, [TreeKind("debug", "", ("distributed",))]),
    (K_NATIVE, {"types": ("native",)},
     [TreeKind("debug", "", ("native",)), TreeKind("release", "", ("native",))]),
])
def test_the_options_select_the_trees_build_makes_with_them(catalog, options, kinds):
    assert catalog.select(**options) == kinds


def test_no_option_selects_every_kind():
    assert set(K_CATALOG.select()) == {
        TreeKind(build_type, sanitizer, features) for build_type in ("debug", "release")
        for sanitizer in ("", "asan") for features in ((), ("distributed",))}
