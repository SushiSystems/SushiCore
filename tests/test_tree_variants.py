# test_tree_variants.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""An enabled feature is part of a tree's name, and a tree never takes another feature set."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.errors import ConfigError
from sushicore.tree_variants import TreeFeature, TreeVariants

K_VARIANTS = TreeVariants((TreeFeature("distributed", "SX_DISTRIBUTED"),
                           TreeFeature("inference", "SX_INFERENCE")))


@pytest.mark.small
@pytest.mark.parametrize(("base", "enabled", "expected"), [
    ("default", (), "default"),
    ("default", ("distributed",), "distributed"),
    ("asan", ("distributed",), "asan-distributed"),
    ("default", ("inference", "distributed"), "distributed-inference"),
])
def test_a_former_name_puts_the_enabled_words_after_the_sanitizer(base, enabled, expected):
    with pytest.deprecated_call():
        assert K_VARIANTS.name(base, enabled) == expected


@pytest.mark.small
def test_a_former_directory_is_the_tree_of_the_variant_and_the_type():
    root = Path("repo")

    with pytest.deprecated_call():
        found = K_VARIANTS.directory(root, "default", "Release", ("distributed",))

    assert found == root / "build" / "distributed-release"


@pytest.mark.small
def test_words_are_in_declared_order_whatever_order_they_are_enabled_in():
    assert K_VARIANTS.words(["inference", "distributed"]) == ("distributed", "inference")


@pytest.mark.small
def test_selections_are_every_set_of_words():
    assert K_VARIANTS.selections() == [
        (), ("distributed",), ("inference",), ("distributed", "inference")]


@pytest.mark.small
def test_defines_set_every_declared_variable():
    assert K_VARIANTS.defines(("inference",)) == ["SX_DISTRIBUTED=OFF", "SX_INFERENCE=ON"]


@pytest.mark.small
def test_a_feature_is_built_with_its_flag_and_cleaned_by_its_word():
    variants = TreeVariants((TreeFeature("distributed", "SX_DISTRIBUTED"),
                             TreeFeature("any-machine", "SX_ANY", "--runs-on any-machine")))

    enabled = ("any-machine", "distributed")
    assert variants.build_flags(enabled) == ["--distributed", "--runs-on any-machine"]
    assert variants.clean_flags(enabled) == ["--distributed", "--any-machine"]
    assert variants.build_flags() == variants.clean_flags() == []


@pytest.mark.small
@pytest.mark.parametrize("define", ["SX_DISTRIBUTED=ON", "SX_INFERENCE:BOOL=OFF", "SX_INFERENCE="])
def test_refuse_defines_refuses_a_feature_variable(define):
    with pytest.raises(ConfigError):
        K_VARIANTS.refuse_defines([define])


@pytest.mark.small
def test_refuse_defines_accepts_another_variable():
    assert K_VARIANTS.refuse_defines(["SX_DISTRIBUTED_PORT=4"]) is None


@pytest.mark.medium
@pytest.mark.parametrize(("cached", "enabled"), [
    ("ON", ()), ("TRUE", ()), ("OFF", ("distributed",)),
])
def test_refuse_another_variant_refuses_a_cache_that_disagrees(tmp_path, cached, enabled):
    (tmp_path / "CMakeCache.txt").write_text(f"SX_DISTRIBUTED:BOOL={cached}\n")

    with pytest.raises(ConfigError, match="sx clean --yes"):
        K_VARIANTS.refuse_another_variant(tmp_path, enabled, "sx clean --yes")


@pytest.mark.medium
@pytest.mark.parametrize(("cache", "enabled"), [
    ("SX_DISTRIBUTED:BOOL=ON\n", ("distributed",)),
    ("SX_DISTRIBUTED:BOOL=OFF\n", ()),
    ("CMAKE_BUILD_TYPE:STRING=Debug\n", ("distributed",)),
])
def test_refuse_another_variant_accepts_a_cache_that_agrees_or_says_nothing(
        tmp_path, cache, enabled):
    (tmp_path / "CMakeCache.txt").write_text(cache)

    assert K_VARIANTS.refuse_another_variant(tmp_path, enabled, "sx clean --yes") is None


@pytest.mark.medium
def test_refuse_another_variant_accepts_a_tree_that_does_not_exist(tmp_path):
    assert K_VARIANTS.refuse_another_variant(tmp_path / "absent", (), "sx clean --yes") is None


@pytest.mark.small
def test_refuse_another_variant_reads_the_cache_through_the_reader_it_is_given():
    def read(build_dir: Path, entry: str) -> str | None:
        return "ON" if entry == "SX_DISTRIBUTED" else None

    with pytest.raises(ConfigError, match="--distributed"):
        K_VARIANTS.refuse_another_variant(Path("tree"), (), "sx clean --yes", read=read)
