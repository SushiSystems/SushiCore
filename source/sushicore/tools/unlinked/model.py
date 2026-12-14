# model.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Defines immutable value types shared across the unlinked checker."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

#: Sentinel value in seen_in indicating a token appeared in two or more distinct files.
K_MULTI_FILE = -1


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
class PythonPrivateDef:
    """Holds one module-private Python definition that passed local AST checks."""

    file_id: int
    path: Path
    line: int
    name: str


@dataclass(frozen=True, slots=True)
class RepoIndex:
    """Holds the single-pass token index and extracted proofs for one repository."""

    root: Path
    files: tuple[FileEntry, ...]
    seen_in: Mapping[str, int]
    roots: frozenset[int]
    aliases: Mapping[int, tuple[str, ...]]
    globs: tuple[GlobRule, ...]
    opaque_dirs: frozenset[str]
    python_privates: tuple[PythonPrivateDef, ...]
    prod_cpp_includers: Mapping[str, frozenset[str]] = field(default_factory=dict)
    test_cpp_includers: Mapping[str, frozenset[str]] = field(default_factory=dict)
    is_closed_repo: bool = False
    unity_binary_scenes: bool = False
