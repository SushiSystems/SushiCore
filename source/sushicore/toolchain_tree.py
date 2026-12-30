# toolchain_tree.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tells CMake which SYCL toolchain a tree is built with, and keeps each tree to its own.

The reasoning is in docs/design/SYCL_TOOLCHAINS/README.md, "The key and the tree".
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from .cmake_cache import cached_value
from .deprecated_name import warn_deprecated
from .errors import ConfigError
from .former_tree_name import former_base

#: The CMake cache entry a CLI hands the name of the toolchain in.
K_TOOLCHAIN_ENTRY = "SUSHI_SYCL_TOOLCHAIN"


def toolchain_definition(toolchain: str) -> str:
    """Returns the configure argument that names *toolchain* to ``SushiSyclToolchains.cmake``."""
    return f"-D{K_TOOLCHAIN_ENTRY}={toolchain}"


def toolchain_base(base: str, toolchain: str) -> str:
    """Returns the former tree name of *base* with *toolchain*. Deprecated: use `TreeName`."""
    warn_deprecated("toolchain_tree.toolchain_base", "tree_name.TreeName")
    return former_base(base, toolchain)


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
