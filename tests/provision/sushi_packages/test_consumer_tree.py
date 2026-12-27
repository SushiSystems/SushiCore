# test_consumer_tree.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The promises of every consumer tree, kept by one whose words are the string enums of a CLI."""

from __future__ import annotations

import enum
from dataclasses import dataclass

import pytest

from sushicore.build_purpose import Purpose
from sushicore.provision.sushi_packages.consumer_tree import IConsumerTree


class BuildWord(str, enum.Enum):
    """Names a build type as the vocabulary of a CLI does."""

    DEBUG = "debug"
    SYMBOLS = "relwithdebinfo"


class SanitizerWord(str, enum.Enum):
    """Names a sanitizer set as the vocabulary of a CLI does."""

    NONE = "none"
    ADDRESS = "address-undefined"
    THREAD = "thread"


@dataclass(frozen=True, slots=True)
class WordTree:
    """A tree of a consumer, with the string enums of its CLI."""

    build_type: str = "release"
    sanitizer: str | None = None
    distributed: bool = False
    purpose: Purpose = Purpose.THIS_MACHINE


@dataclass
class TreeWorld:
    """A thread sanitized tree under test."""

    tree: IConsumerTree


class TreeContract:
    """The promises every :class:`IConsumerTree` keeps; a subclass supplies the world."""

    def test_the_build_type_and_the_sanitizer_compare_with_plain_words(self, world):
        assert world.tree.build_type.lower() == "relwithdebinfo"
        assert world.tree.sanitizer == "thread"

    def test_the_layer_and_the_purpose_are_what_the_tree_was_made_with(self, world):
        assert world.tree.distributed is True
        assert world.tree.purpose is Purpose.ANY_MACHINE


@pytest.mark.small
class TestATreeOfStringEnumsKeepsTheTreeContract(TreeContract):
    """The tree type of a CLI, whose vocabulary is string enums."""

    @pytest.fixture
    def world(self):
        return TreeWorld(WordTree(BuildWord.SYMBOLS, SanitizerWord.THREAD, True,
                                  Purpose.ANY_MACHINE))
