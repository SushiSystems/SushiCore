# toolchain_search.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the files of a toolchain through a setting, below the dependency roots or on PATH."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Sequence, final

from ...cmake_cache import cached_value
from ..glob_search import first_glob_match
from ..home import installed_toolchain

if TYPE_CHECKING:
    from ..config import ProvisionConfig


@final
class ToolchainSearch:
    """Answers where one machine keeps the files of its toolchains."""

    def __init__(self, settings: ProvisionConfig, roots: Sequence[Path], *,
                 tree: Path | None = None,
                 is_file: Callable[[Path], bool] = Path.is_file,
                 which: Callable[[str], str | None] = shutil.which,
                 first_glob: Callable[[list[str]], str] = first_glob_match,
                 cached_value: Callable[[Path, str], str | None] = cached_value) -> None:
        """Bind the search to the settings of a module and to what reads the machine.

        Args:
            settings: The module's settings; a path in one wins over the dependency roots.
            roots: The dependency roots, the first match wins.
            tree: The build tree the question is about, or None when it is about none.
            is_file: Tells whether a candidate is a file.
            which: Gives the path of a program on PATH, or None.
            first_glob: Gives the best match among glob patterns, or ''.
            cached_value: Gives the value of an entry in the CMake cache of a tree, or None.
        """
        self._settings = settings
        self._roots = tuple(roots)
        self._tree = tree
        self._is_file = is_file
        self._which = which
        self._first_glob = first_glob
        self._cached_value = cached_value

    def of_tree(self, tree: Path) -> ToolchainSearch:
        """Return this search for the build tree *tree*, whose CMake cache it may read."""
        return ToolchainSearch(self._settings, self._roots, tree=tree, is_file=self._is_file,
                               which=self._which, first_glob=self._first_glob,
                               cached_value=self._cached_value)

    @property
    def settings(self) -> ProvisionConfig:
        """Return the settings the search was bound to."""
        return self._settings

    @property
    def windows(self) -> bool:
        """Return whether the settings are those of a Windows machine."""
        return self._settings.platform == "windows"

    def configured(self, value: str) -> Path | None:
        """Return the path the setting *value* names, or None for an empty one."""
        return Path(self._settings.expand(value)) if value else None

    def cached(self, entry: str) -> Path | None:
        """Return the path the entry *entry* of the tree's CMake cache names, or None."""
        value = self._cached_value(self._tree, entry) if self._tree is not None else None
        return Path(value) if value else None

    def is_file(self, path: Path) -> bool:
        """Tell whether *path* is a file."""
        return self._is_file(path)

    def installed(self, folders: Sequence[str], relative: Path) -> Path | None:
        """Return the root of the first toolchain folder that holds the file *relative*.

        Args:
            folders: The names a toolchain's folder may have, the preferred one first.
        """
        for folder in folders:
            found = installed_toolchain(folder, relative, self._roots, self._is_file)
            if found is not None:
                return found.parents[len(relative.parts) - 1]
        return None

    def on_path(self, *names: str) -> str:
        """Return the path of the first of the programs *names* on PATH, or ''."""
        return next((found for found in map(self._which, names) if found), "")

    def matching(self, patterns: Sequence[str]) -> str:
        """Return the best file of the glob *patterns*, or ''."""
        return self._first_glob(list(patterns))
