# unity_binary_reference_collector.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Keeps the assets that binary Unity files reference by GUID, which the text scan cannot read."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path, PurePosixPath
from typing import final

from sushicore.tools.unlinked.adapters.unity_cs import K_GUID_RE
from sushicore.tools.unlinked.adapters.unity_serialized_header import (
    K_HEADER_BYTES,
    data_offset,
    guid_key,
    referenced_keys,
)
from sushicore.tools.unlinked.model import FileEntry, StackFacts

K_FACTS_KEY = "unity_binary_references"
K_ASSETS = "Assets"
K_META_SUFFIX = ".meta"
#: Unity file kinds that may be stored as binary serialized files and reference other assets.
K_SERIALIZED_EXTS = frozenset({
    ".asset", ".unity", ".prefab", ".mat", ".controller", ".overridecontroller", ".anim", ".mask",
    ".lighting", ".terrainlayer", ".playable", ".mixer", ".spriteatlas", ".physicmaterial",
    ".rendertexture", ".cubemap", ".flare", ".guiskin", ".brush", ".signal",
})
#: The most bytes read before a file's object data; a larger header is read no further.
K_METADATA_LIMIT = 64 * 1024 * 1024


def _read_head(path: Path, size: int) -> bytes:
    """Returns at most the first size bytes of the file at path."""
    with path.open("rb") as handle:
        return handle.read(size)


@final
class UnityBinaryReferenceCollector:
    """Maps each .meta GUID to its asset and reads the GUID table of every binary serialized file.

    A binary file whose header it cannot read keeps the whole Assets folder, so nothing it might
    reference is reported.
    """

    def __init__(self, read_head: Callable[[Path, int], bytes] = _read_head) -> None:
        """Takes the byte reader, so a test can stand in for the disk."""
        self._read_head = read_head
        self._target_by_key: dict[bytes, str] = {}
        self._binaries: list[Path] = []

    @property
    def key(self) -> str:
        """Names the facts in RepoIndex.facts."""
        return K_FACTS_KEY

    def observe(self, entry: FileEntry, text: str | None, is_whole: bool) -> None:
        """Records a .meta GUID with its asset, or a binary serialized file to read at the end."""
        rel_path = entry.rel_path
        if rel_path.endswith(K_META_SUFFIX) and text is not None and is_whole:
            match = K_GUID_RE.search(text)
            if match is not None:
                self._target_by_key[guid_key(match.group(1).lower())] = rel_path[:-len(K_META_SUFFIX)]
        elif entry.is_binary and PurePosixPath(rel_path).suffix.lower() in K_SERIALIZED_EXTS:
            self._binaries.append(entry.abs_path)

    def facts(self) -> StackFacts:
        """Returns the assets the binary files reference, or Assets as opaque after an unreadable header."""
        keys = frozenset(self._target_by_key)
        kept: set[str] = set()
        for path in self._binaries:
            offset = data_offset(self._read_head(path, K_HEADER_BYTES))
            if offset is None:
                return StackFacts(opaque_dirs=frozenset({K_ASSETS}))
            metadata = self._read_head(path, min(offset, K_METADATA_LIMIT))
            kept.update(self._target_by_key[key] for key in referenced_keys(metadata, keys))
        return StackFacts(kept_paths=frozenset(kept))
