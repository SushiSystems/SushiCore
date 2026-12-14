# unity_cs.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Supplies Unity and C# roots and .meta GUID aliasing for scene/prefab references."""

from __future__ import annotations

import re
from pathlib import PurePosixPath
from typing import final

from sushicore.tools.unlinked.model import FileEntry, GlobRule, PythonPrivateDef

K_UNITY_ROOT_PREFIXES = (
    "ProjectSettings/", "Packages/", "UserSettings/",
    "Assets/Resources/", "Assets/StreamingAssets/", "Assets/Editor/", "Assets/Plugins/",
)
K_UNITY_ROOT_EXTS = frozenset({".meta", ".unity", ".asmdef", ".asmref", ".csproj", ".sln"})
K_GUID_RE = re.compile(r"^guid:\s*([0-9a-fA-F]{32})\s*$", re.MULTILINE)


@final
class UnityCsAdapter:
    """Identifies Unity magic folders, assembly roots and .meta GUID aliases."""

    def detect(self, paths: frozenset[str]) -> bool:
        """Reports whether the repository contains Unity assets or .meta files."""
        return any(
            path.startswith("Assets/") or path.endswith((".meta", ".unity", ".asmdef"))
            for path in paths
        )

    def is_root(self, entry: FileEntry, all_paths: frozenset[str]) -> bool:
        """Reports whether a Unity/C# file is a magic folder asset, scene, meta or project file."""
        rel = entry.rel_path
        posix = PurePosixPath(rel)
        if posix.suffix.lower() in K_UNITY_ROOT_EXTS:
            return True
        if rel.startswith(K_UNITY_ROOT_PREFIXES):
            return True
        if "/Resources/" in rel or "/Editor/" in rel or "/Tests/" in rel or "/StreamingAssets/" in rel:
            return True
        return False

    def aliases_of(self, entry: FileEntry, text: str | None) -> tuple[tuple[str, str], ...]:
        """Attaches the 32-hex GUID from a .meta file as an alias of its target asset or script."""
        if not entry.rel_path.endswith(".meta") or text is None:
            return ()
        match = K_GUID_RE.search(text)
        if match is None:
            return ()
        target = entry.rel_path[:-len(".meta")]
        return ((target, match.group(1)),)

    def extract_globs(self, entry: FileEntry, text: str) -> tuple[GlobRule, ...]:
        """Returns no extra globs beyond universal glob extraction."""
        return ()

    def opaque_dirs(self, entry: FileEntry, text: str) -> tuple[str, ...]:
        """Returns no text-derived opaque directories; binary scenes are flagged on RepoIndex."""
        return ()

    def extract_python_privates(
        self, entry: FileEntry, text: str,
    ) -> tuple[PythonPrivateDef, ...]:
        """Returns no Python private definitions for Unity/C# files."""
        return ()
