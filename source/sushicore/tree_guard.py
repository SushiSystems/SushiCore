# tree_guard.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Judges whether a configure may use a build tree, by every rule of a tree, in one call.

The reasoning is in the build trees document in the version history, section `tree_guard`.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import final

from .build_admission import refuse_a_stopped_gate
from .build_tree import refuse_another_build_type
from .cmake_driver_port import CMakeDriverPort
from .tree_reuse import refuse_unreusable_tree
from .tree_variants import TreeVariants


@final
@dataclass(frozen=True, slots=True)
class VariantClaim:
    """The feature set the name of a build tree claims.

    Attributes:
        variants: The features the CLI declares.
        enabled: The words this build turns on.
        clean_command: The command that removes the tree, named in a refusal.
    """

    variants: TreeVariants
    enabled: Collection[str]
    clean_command: str


def refuse_unfit_tree(driver: CMakeDriverPort, build_dir: Path, *, build_type: str,
                      generator: str, source: Path, program: str,
                      defines: Sequence[str] = (), variant: VariantClaim | None = None) -> None:
    """Raises when a configure of *source* as *build_type* may not use *build_dir*.

    Args:
        generator: The generator this build wants; empty is the platform default.
        source: The folder CMake is configured from, which is not always the checkout root.
        program: The CLI's name, which a refusal points at.
        defines: The caller's extra `VAR=VALUE` entries.
        variant: What the tree's name claims; None when the caller chose the tree's path.

    Raises:
        ConfigError: The tree, or a define, does not fit this build.
        BuildStoppedError: The owner stopped builds of the tree.
    """
    refuse_another_build_type(build_dir, build_type, defines, driver.cached_value)
    if variant is not None:
        variant.variants.refuse_another_variant(build_dir, variant.enabled, variant.clean_command,
                                                driver.cached_value)
    refuse_a_stopped_gate(build_dir)
    refuse_unreusable_tree(driver, build_dir, generator=generator, root=source, program=program)
