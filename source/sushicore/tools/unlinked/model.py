# model.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Defines immutable value types shared across the unlinked checker."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

K_MULTI_FILE = -1
K_KNOWN_FINDINGS_FILE = "tools/known_findings.toml"


@dataclass(frozen=True, slots=True)
class FileEntry:
    """Holds metadata for one repository file indexed during the scan."""

    file_id: int
    rel_path: str
    abs_path: Path
    is_binary: bool


@dataclass(frozen=True, slots=True)
class GlobRule:
    """Holds a glob pattern anchored to a repository-relative directory."""

    base_dir: str
    pattern: str


@dataclass(frozen=True, slots=True)
class StackFacts:
    """Holds what one stack's collector learned in the scan: folders and files it keeps alive and its own data."""

    opaque_dirs: frozenset[str] = frozenset()
    kept_paths: frozenset[str] = frozenset()
    data: object = None


@dataclass(frozen=True, slots=True)
class Finding:
    """Holds one finding of a stack rule: the file, the line and the message."""

    path: Path
    line: int
    message: str


@dataclass(frozen=True, slots=True)
class RepoIndex:
    """Holds the single-pass token index, the generic proofs and each stack's facts for one repository."""

    root: Path
    files: tuple[FileEntry, ...]
    seen_in: Mapping[str, int]
    roots: frozenset[int]
    aliases: Mapping[int, tuple[str, ...]]
    globs: tuple[GlobRule, ...]
    opaque_dirs: frozenset[str]
    facts: Mapping[str, StackFacts] = field(default_factory=dict)
    kept_paths: frozenset[str] = frozenset()
    is_closed_repo: bool = False

    def facts_of(self, key: str) -> object:
        """Returns the data the collector named *key* gathered, or None when it did not run."""
        found = self.facts.get(key)
        return None if found is None else found.data
