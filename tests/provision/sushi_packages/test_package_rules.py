# test_package_rules.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for the rules by which a tree decides how its packages are built."""

from __future__ import annotations

import pytest

from sushicore.build_purpose import Purpose, PurposeSwitch
from sushicore.provision.sushi_packages.package_rules import PackageRules

from .test_consumer_tree import BuildWord, SanitizerWord, WordTree

K_RULES = PackageRules(PurposeSwitch("X_ANY_MACHINE", ("kernels",)),
                       distributed=("runtime", "kernels"), thread_by_flag=("log", "kernels"),
                       thread_by_type=("runtime",))


@pytest.mark.small
@pytest.mark.parametrize(("tree", "expected"), [
    (WordTree(), "release"),
    (WordTree(BuildWord.DEBUG), "release"),
    (WordTree(BuildWord.SYMBOLS), "relwithdebinfo"),
    (WordTree("RelWithDebInfo", SanitizerWord.NONE), "relwithdebinfo"),
    (WordTree(BuildWord.SYMBOLS, SanitizerWord.ADDRESS), "release"),
    (WordTree(BuildWord.DEBUG, SanitizerWord.THREAD), "relwithdebinfo"),
    (WordTree("release", "thread"), "relwithdebinfo"),
])
def test_only_a_thread_sanitizer_tree_asks_for_symbols_its_type_does_not(tree, expected):
    """Check that a sanitized tree links Release packages, except where TSan must name a race."""
    assert K_RULES.build_type(tree) == expected


@pytest.mark.small
@pytest.mark.parametrize("tree", [
    WordTree(), WordTree(sanitizer=SanitizerWord.NONE), WordTree(sanitizer=SanitizerWord.ADDRESS)])
def test_a_tree_that_asks_for_nothing_gives_no_library_an_option(tree):
    """Check a plain tree and one whose sanitizer covers its own code alone."""
    assert K_RULES.options(tree) == {}


@pytest.mark.small
def test_a_distributed_tree_asks_it_of_the_libraries_that_have_the_layer():
    """Check that a library outside the list is not named."""
    assert K_RULES.options(WordTree(distributed=True)) == {
        "runtime": ("--distributed",), "kernels": ("--distributed",)}


@pytest.mark.small
def test_a_thread_sanitizer_tree_asks_each_library_in_the_words_its_cli_takes():
    """Check both spellings."""
    assert K_RULES.options(WordTree(sanitizer=SanitizerWord.THREAD)) == {
        "log": ("--sanitize", "thread"), "kernels": ("--sanitize", "thread"),
        "runtime": ("--type", "tsan")}


@pytest.mark.small
def test_the_options_of_one_library_follow_each_other():
    """Check that no rule drops what another one asked of the same library."""
    tree = WordTree(sanitizer="thread", distributed=True, purpose=Purpose.ANY_MACHINE)
    assert K_RULES.options(tree) == {
        "kernels": ("--runs-on", "any-machine", "--distributed", "--sanitize", "thread"),
        "log": ("--sanitize", "thread"),
        "runtime": ("--distributed", "--type", "tsan")}


@pytest.mark.small
def test_a_tree_for_any_machine_names_no_gpu_of_this_one():
    """Check that a tree for this machine leaves the question to the resolver."""
    gpus = K_RULES.gpus(WordTree(purpose=Purpose.ANY_MACHINE))
    assert gpus is not None and gpus() == ""
    assert K_RULES.gpus(WordTree()) is None
