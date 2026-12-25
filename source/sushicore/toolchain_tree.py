# toolchain_tree.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Gives a build with another SYCL toolchain than the default a tree of its own.

The reasoning is in docs/design/SYCL_TOOLCHAINS/README.md, "The key and the tree".
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from .cmake_cache import cached_value
from .errors import ConfigError
from .provision.config import K_DEFAULT_TOOLCHAIN
from .tree_variants import K_PLAIN_NAME

#: The CMake cache entry a CLI hands the name of the toolchain in.
K_TOOLCHAIN_ENTRY = "SUSHI_SYCL_TOOLCHAIN"


def toolchain_definition(toolchain: str) -> str:
    """Returns the configure argument that names *toolchain* to ``SushiSyclToolchains.cmake``."""
    return f"-D{K_TOOLCHAIN_ENTRY}={toolchain}"


def toolchain_base(base: str, toolchain: str) -> str:
    """Returns the tree name of *base* built with *toolchain*; *base* for the default toolchain.

    The words of a tree's features follow it, as :class:`~sushicore.tree_variants.TreeVariants`
    appends them.
    """
    if toolchain == K_DEFAULT_TOOLCHAIN:
        return base
    return toolchain if base == K_PLAIN_NAME else f"{base}-{toolchain}"


def toolchain_folder(folder: str, toolchain: str) -> str:
    """Returns the folder of `build/` that *folder* is with *toolchain*; its name ends in a build type."""
    base, _, build_type = folder.rpartition("-")
    return f"{toolchain_base(base, toolchain)}-{build_type}"


def refuse_another_toolchain(build_dir: Path, toolchain: str,
                             read: Callable[[Path, str], str | None] = cached_value) -> None:
    """Raises ConfigError when a configure would give *build_dir* a toolchain not its own.

    Args:
        read: Returns what the cache of a tree holds for an entry, or None.
    """
    cached = read(Path(build_dir), K_TOOLCHAIN_ENTRY)
    if cached and cached != toolchain:
        raise ConfigError(f"{build_dir} is built with the {cached} toolchain; a build with "
                          f"{toolchain} has a tree of its own. Delete {build_dir} if its name is "
                          f"wrong.")
