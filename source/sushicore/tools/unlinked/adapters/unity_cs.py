# unity_cs.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Leaves a Unity project out of the unlinked checker: every file in its folders is a root."""

from __future__ import annotations

from typing import final

from sushicore.tools.unlinked.model import FileEntry, GlobRule

#: The folders of a Unity project; nothing in them is ever reported as unlinked.
K_UNITY_FOLDERS = ("Assets/", "Packages/", "ProjectSettings/", "UserSettings/")


def _is_in_unity_folder(rel_path: str) -> bool:
    """Reports whether a path lies in a Unity project folder, at the root or below another folder."""
    return rel_path.startswith(K_UNITY_FOLDERS) or any("/" + folder in rel_path for folder in K_UNITY_FOLDERS)


@final
class UnityCsAdapter:
    """Makes every file of a Unity project a root, so the checker judges none of them."""

    def detect(self, paths: frozenset[str]) -> bool:
        """Reports whether the repository holds a Unity project."""
        return any(path.endswith("ProjectSettings/ProjectVersion.txt") or path.startswith("Assets/") for path in paths)

    def is_root(self, entry: FileEntry, all_paths: frozenset[str]) -> bool:
        """Reports whether the file lies in a Unity project folder."""
        return _is_in_unity_folder(entry.rel_path)

    def aliases_of(self, entry: FileEntry, text: str | None) -> tuple[tuple[str, str], ...]:
        """Returns no aliases; a Unity file is a root and needs none."""
        return ()

    def extract_globs(self, entry: FileEntry, text: str) -> tuple[GlobRule, ...]:
        """Returns no globs."""
        return ()

    def opaque_dirs(self, entry: FileEntry, text: str) -> tuple[str, ...]:
        """Returns no opaque folders."""
        return ()
