# unity_type_discovery_collector.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Keeps the Unity assets whose script type C# code finds by a `t:<Type>` search filter."""

from __future__ import annotations

import re
from pathlib import PurePosixPath
from typing import final

from sushicore.tools.unlinked.adapters.unity_cs import K_GUID_RE
from sushicore.tools.unlinked.model import FileEntry, StackFacts

K_FACTS_KEY = "unity_type_discovery"
K_SCRIPT_META_SUFFIX = ".cs.meta"
K_TYPE_FILTER_RE = re.compile(r'"t:([A-Za-z_][A-Za-z0-9_]*)')
K_MAIN_SCRIPT_RE = re.compile(r"m_Script: \{fileID: -?\d+, guid: ([0-9a-fA-F]{32})")


@final
class UnityTypeDiscoveryCollector:
    """Records each script's GUID, each asset's script and each type a `t:` filter names."""

    def __init__(self) -> None:
        """Starts with nothing recorded."""
        self._script_by_guid: dict[str, str] = {}
        self._guid_by_asset: dict[str, str] = {}
        self._found_types: set[str] = set()

    @property
    def key(self) -> str:
        """Names the facts in RepoIndex.facts."""
        return K_FACTS_KEY

    def observe(self, entry: FileEntry, text: str | None, is_whole: bool) -> None:
        """Reads a script's .meta, a C# file's type filters or a ScriptableObject asset's script."""
        if text is None:
            return
        rel_path = entry.rel_path
        suffix = PurePosixPath(rel_path).suffix.lower()
        if rel_path.endswith(K_SCRIPT_META_SUFFIX):
            match = K_GUID_RE.search(text)
            if match is not None:
                stem = PurePosixPath(rel_path[:-len(K_SCRIPT_META_SUFFIX)]).name
                self._script_by_guid[match.group(1).lower()] = stem
        elif suffix == ".cs":
            self._found_types.update(K_TYPE_FILTER_RE.findall(text))
        elif suffix == ".asset" and rel_path not in self._guid_by_asset:
            match = K_MAIN_SCRIPT_RE.search(text)
            if match is not None:
                self._guid_by_asset[rel_path] = match.group(1).lower()

    def facts(self) -> StackFacts:
        """Returns the assets whose script type a `t:` filter names."""
        return StackFacts(kept_paths=frozenset(
            path for path, guid in self._guid_by_asset.items()
            if self._script_by_guid.get(guid) in self._found_types
        ))
