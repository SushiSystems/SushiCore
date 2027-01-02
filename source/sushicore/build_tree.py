# build_tree.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Keeps each build tree to the build type in its name, and gives the type of a package.

The reasoning is in the build trees document in the version history, section `build_tree`.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path

from .cmake_cache import cached_value
from .errors import ConfigError

#: The build type every Sushi CLI builds unless told otherwise.
K_DEFAULT_BUILD_TYPE = "Debug"

#: The package build type a Debug, MinSizeRel or sanitized consumer links.
K_RELEASE_PACKAGE_TYPE = "release"


def tree_dir(root: Path, name: str, build_type: str) -> Path:
    """Returns `build/<name>-<type>` under *root*, a tree of the former names.

    :meth:`~sushicore.tree_name.TreeName.directory` gives a tree of the names of today.
    """
    return Path(root) / "build" / f"{name}-{build_type.lower()}"


def package_build_type(build_type: str, sanitized: bool = False) -> str:
    """Returns the build type of the library packages a consumer of *build_type* links.

    A Debug consumer is unoptimised host code against the release runtime and the Release
    packages beneath it, and a sanitized one instruments only its own code, so both link Release
    packages; so does MinSizeRel, which no library CLI builds. RelWithDebInfo links its own kind.
    """
    lowered = build_type.lower()
    if sanitized or lowered != "relwithdebinfo":
        return K_RELEASE_PACKAGE_TYPE
    return lowered


def refuse_another_build_type(
        build_dir: Path, build_type: str, defines: Sequence[str] = (),
        read: Callable[[Path, str], str | None] = cached_value) -> None:
    """Raises ConfigError when a configure would give *build_dir* a build type not its own.

    A tree configured as another type would recompile every unit under that type's flags and
    stop being the tree its name says. *defines* are the caller's extra `VAR=VALUE` entries; one
    naming CMAKE_BUILD_TYPE is refused, because the type picks the tree. *read* returns what
    the cache of a tree holds for an entry, or None.
    """
    for define in defines:
        if define.split("=", 1)[0].split(":", 1)[0] == "CMAKE_BUILD_TYPE":
            raise ConfigError(f"-D {define}: the build type is chosen with --type, which picks "
                              f"the tree of that type")
    cached = read(Path(build_dir), "CMAKE_BUILD_TYPE")
    if cached and cached != build_type:
        raise ConfigError(f"{build_dir} is a {cached} tree; a {build_type} build has a tree of "
                          f"its own. Delete {build_dir} if its name is wrong.")
