# unity_scene_collector.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Keeps every file under Assets/ when a Unity scene or prefab is stored in binary form."""

from __future__ import annotations

from pathlib import PurePosixPath
from typing import final

from sushicore.tools.unlinked.model import FileEntry, StackFacts

K_FACTS_KEY = "unity_scenes"
K_UNITY_SCENE_EXTS = frozenset({".unity", ".prefab"})
K_ASSETS = "Assets"


@final
class UnitySceneCollector:
    """Notes a binary scene or prefab, whose references the scan cannot read."""

    def __init__(self) -> None:
        """Starts having seen no binary scene."""
        self._has_binary_scene = False

    @property
    def key(self) -> str:
        """Names the facts in RepoIndex.facts."""
        return K_FACTS_KEY

    def observe(self, entry: FileEntry, text: str | None, is_whole: bool) -> None:
        """Notes the entry when it is a binary .unity or .prefab file."""
        if entry.is_binary and PurePosixPath(entry.rel_path).suffix.lower() in K_UNITY_SCENE_EXTS:
            self._has_binary_scene = True

    def facts(self) -> StackFacts:
        """Returns Assets/ as an opaque folder once a binary scene was seen."""
        return StackFacts(opaque_dirs=frozenset({K_ASSETS}) if self._has_binary_scene else frozenset())
