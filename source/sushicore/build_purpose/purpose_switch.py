# purpose_switch.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tells a project and the libraries below it what a build is made for.

The reasoning is in docs/design/BUILD_PURPOSE/README.md, "What a purpose changes".
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import final

from ..tree_variants import TreeFeature
from .purpose import Purpose

#: The flag of every command that takes a purpose.
K_RUNS_ON_FLAG = "--runs-on"


@final
@dataclass(frozen=True, slots=True)
class PurposeSwitch:
    """The one CMake variable a project reads the purpose from.

    A CLI declares one when its project builds something else for any machine than for this one.
    A CLI without one shows no ``--runs-on`` and has no second tree.

    Args:
        variable: The cache variable, ON for any machine, such as ``SB_ANY_MACHINE``.
        libraries: The Sushi libraries below the project whose own ``build`` takes ``--runs-on``.
    """

    variable: str
    libraries: tuple[str, ...] = ()

    @property
    def feature(self) -> TreeFeature:
        """Returns the feature that gives a tree for any machine a name of its own."""
        word = Purpose.ANY_MACHINE.value
        return TreeFeature(word, self.variable, f"{K_RUNS_ON_FLAG} {word}")

    def words(self, purpose: Purpose) -> tuple[str, ...]:
        """Returns the words of a tree's name that say it is built for *purpose*."""
        return (self.feature.word,) if purpose is Purpose.ANY_MACHINE else ()

    def library_options(self, purpose: Purpose) -> Mapping[str, tuple[str, ...]]:
        """Returns the extra ``build`` arguments that make each library's package for *purpose*.

        A package for this machine takes none, since that is what a library builds unless told
        otherwise.
        """
        if purpose is Purpose.THIS_MACHINE:
            return {}
        return {name: (K_RUNS_ON_FLAG, purpose.value) for name in self.libraries}
