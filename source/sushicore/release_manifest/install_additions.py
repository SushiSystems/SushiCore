# install_additions.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The files and folders a placed install may gain after its release was sealed."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import final

from .errors import ReleaseManifestError

K_FORBIDDEN_CHARACTERS = frozenset("*?[]\\:")
K_FORBIDDEN_SEGMENTS = frozenset({"", ".", ".."})


def _checked_paths(paths: Iterable[str], kind: str) -> frozenset[str]:
    """Returns *paths* as a set once each is an exact relative path under the release root."""
    if isinstance(paths, str):
        raise ReleaseManifestError(f"the {kind}s an install gains are a set of paths, not the "
                                   f"string {paths!r}")
    checked = frozenset(paths)
    for path in sorted(checked, key=str):
        if not isinstance(path, str) or K_FORBIDDEN_CHARACTERS & set(path) or \
                K_FORBIDDEN_SEGMENTS & set(path.split("/")):
            raise ReleaseManifestError(
                f"the {kind} {path!r} an install gains is not an exact relative path with `/` "
                "separators; globs, `.`, `..`, drives and empty segments are refused")
    return checked


@final
@dataclass(frozen=True, slots=True)
class InstallAdditions:
    """Names what an install may hold beyond its manifest once it is placed.

    An addition only excuses a file the manifest does not name; a file the manifest names is
    compared with its digest wherever it lies.

    Attributes:
        files: Exact paths under the release root, with `/` separators.
        folders: Paths of folders under the release root; every file below one is excused, a
            file beside it or of the same name is not.
    """

    files: frozenset[str] = field(default_factory=frozenset)
    folders: frozenset[str] = field(default_factory=frozenset)

    def __post_init__(self) -> None:
        """Refuses a path that is not exact and relative, and stores both sets frozen."""
        object.__setattr__(self, "files", _checked_paths(self.files, "file"))
        object.__setattr__(self, "folders", _checked_paths(self.folders, "folder"))

    def is_empty(self) -> bool:
        """Reports whether no file and no folder is named."""
        return not (self.files or self.folders)

    def covers(self, path: str) -> bool:
        """Reports whether *path*, under the release root with `/` separators, is an addition."""
        if path in self.files:
            return True
        segments = path.split("/")
        return any("/".join(segments[:depth]) in self.folders for depth in range(1, len(segments)))
