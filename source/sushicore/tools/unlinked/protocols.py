# protocols.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Defines narrow Protocol interfaces for file sources and ecosystem adapters."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Protocol

from sushicore.tools.unlinked.model import FileEntry, GlobRule, PythonPrivateDef


class FileSource(Protocol):
    """Supplies tracked file paths and streaming text chunks for one repository."""

    def list_paths(self) -> tuple[str, ...]:
        """Returns sorted POSIX-relative paths of all repository-owned files."""
        ...

    def abs_path(self, rel_path: str) -> Path:
        """Returns the absolute path corresponding to a relative path."""
        ...

    def is_binary(self, rel_path: str) -> bool:
        """Reports whether the file should be treated as binary without text scanning."""
        ...

    def iter_chunks(self, rel_path: str) -> Iterator[str]:
        """Yields overlapping text chunks for a non-binary file."""
        ...

    def read_small_text(self, rel_path: str) -> str | None:
        """Returns full text when the file fits the small-file cap, else None."""
        ...


class EcosystemAdapter(Protocol):
    """Supplies stack-specific roots, aliases, globs and candidates for one ecosystem."""

    def detect(self, paths: frozenset[str]) -> bool:
        """Reports whether this adapter applies to the repository."""
        ...

    def is_root(self, entry: FileEntry, all_paths: frozenset[str]) -> bool:
        """Reports whether the file is an entry point or never-unlinked root."""
        ...

    def aliases_of(self, entry: FileEntry, text: str | None) -> tuple[tuple[str, str], ...]:
        """Returns (target_rel_path, token) pairs proving another file references target."""
        ...

    def extract_globs(self, entry: FileEntry, text: str) -> tuple[GlobRule, ...]:
        """Extracts build, config or discovery glob patterns declared in this file."""
        ...

    def opaque_dirs(self, entry: FileEntry, text: str) -> tuple[str, ...]:
        """Returns directories that must be treated as linked due to dynamic discovery."""
        ...

    def extract_python_privates(
        self, entry: FileEntry, text: str,
    ) -> tuple[PythonPrivateDef, ...]:
        """Extracts locally-unused module-private Python definitions from this file."""
        ...
