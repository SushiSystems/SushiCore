# memory_source.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Supplies an in-memory FileSource for the unlinked checker tests."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import final


@final
class MemorySource:
    """Serves a virtual repository from memory as a FileSource."""

    def __init__(self, files: dict[str, str], binaries: frozenset[str] = frozenset()) -> None:
        """Stores virtual POSIX paths, text bodies and binary flags."""
        self._files = files
        self._binaries = binaries

    def list_paths(self) -> tuple[str, ...]:
        """Returns sorted virtual relative paths."""
        return tuple(sorted(self._files))

    def abs_path(self, rel_path: str) -> Path:
        """Returns a synthetic absolute path under /repo."""
        return Path("/repo") / rel_path

    def is_binary(self, rel_path: str) -> bool:
        """Reports whether rel_path is marked binary."""
        return rel_path in self._binaries

    def iter_chunks(self, rel_path: str) -> Iterator[str]:
        """Yields the full virtual text as one chunk."""
        yield self._files[rel_path]

    def read_small_text(self, rel_path: str) -> str | None:
        """Returns the virtual text body."""
        return self._files[rel_path]
