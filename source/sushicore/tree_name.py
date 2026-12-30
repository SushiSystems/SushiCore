# tree_name.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Names a build tree by its compiler, its build type and the words of its flags, in that order.

The reasoning is in docs/design/TREE_VARIANTS/README.md, "The name of a tree".
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import final

from .cmake_cache import cached_value
from .compiler_name import K_COMPILER_NAMES, compiler_name
from .former_tree_name import former_folders

#: The folder of a checkout that holds its build trees.
K_BUILD_FOLDER = "build"


@final
@dataclass(frozen=True, slots=True)
class TreeName:
    """What tells one build tree of a checkout from the others.

    Attributes:
        compiler: The SYCL toolchain, or in a project that chooses none the word of its compiler.
        build_type: The CMake build type, in any case.
        sanitizer: The word of the sanitizer, such as `asan`; empty without one.
        features: The words of the features the tree is built with, in the order the CLI declares.
    """

    compiler: str
    build_type: str
    sanitizer: str = ""
    features: tuple[str, ...] = ()

    @property
    def folder(self) -> str:
        """Returns the tree's folder below `build/`: `<compiler>-<type>` and the words of its flags."""
        words = (self.compiler, self.build_type.lower(), self.sanitizer, *self.features)
        return "-".join(word for word in words if word)

    @property
    def former(self) -> tuple[str, ...]:
        """Returns the folders releases before 0.33.0 gave the tree, one of which a CLI used."""
        return former_folders(self.compiler, self.build_type, self.sanitizer, self.features)

    def directory(self, root: Path,
                  read: Callable[[Path, str], str | None] = cached_value) -> Path:
        """Returns the tree under *root*, which is the one of the former name while that is there.

        A tree is tied to its path, so one that was configured under its former name is used on
        and never compiled again for its name. Any other gets the name of :attr:`folder`.

        Args:
            read: Returns what the cache of a tree holds for an entry, or None.
        """
        build = Path(root) / K_BUILD_FOLDER
        named = build / self.folder
        if _is_configured(named, read):
            return named
        kept = (build / folder for folder in self.former)
        return next((tree for tree in kept if self._is_own_former_tree(tree, read)), named)

    def _is_own_former_tree(self, tree: Path, read: Callable[[Path, str], str | None]) -> bool:
        """Tells whether *tree*, a folder of the former name, was configured with this compiler.

        The former name says a SYCL toolchain, and of any other compiler nothing, so for those the
        cache is asked.
        """
        if not _is_configured(tree, read):
            return False
        cached = read(tree, "CMAKE_CXX_COMPILER")
        return (self.compiler not in K_COMPILER_NAMES or not cached
                or compiler_name(cached) == self.compiler)


def _is_configured(tree: Path, read: Callable[[Path, str], str | None]) -> bool:
    """Tells whether CMake has written a cache into *tree*."""
    return read(tree, "CMAKE_HOME_DIRECTORY") is not None
