# built_digests.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Records, in a build tree, the package digests the tree was compiled against."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Protocol, final

#: The end of the file name a module CLI keeps a tree's package digests in, after ``.<module>``.
K_DIGESTS_SUFFIX = "_package_digests.json"


class IDigestRecord(Protocol):
    """Reads and writes the package digests a build tree was compiled against."""

    def read(self, tree: Path) -> dict[str, str] | None:
        """Return the digest of each library, by name, or None when *tree* records none."""

    def save(self, tree: Path, digests: Mapping[str, str]) -> None:
        """Record *digests* for *tree*."""


@final
class MemoryDigestRecord:
    """Keeps the digests of each tree in a dictionary and writes no file.

    Attributes:
        trees: The digests recorded for each tree.
    """

    def __init__(self, trees: Mapping[Path, Mapping[str, str]] | None = None) -> None:
        """Start with a copy of *trees*, none when ``None``."""
        self.trees = {tree: dict(digests) for tree, digests in (trees or {}).items()}

    def read(self, tree: Path) -> dict[str, str] | None:
        """Return the digests recorded for *tree*, or None."""
        found = self.trees.get(tree)
        return None if found is None else dict(found)

    def save(self, tree: Path, digests: Mapping[str, str]) -> None:
        """Keep a copy of *digests* for *tree*."""
        self.trees[tree] = dict(digests)


@final
class DigestRecord:
    """Keeps the digests in a JSON file of the build tree."""

    def __init__(self, file_name: str) -> None:
        """Name the file the digests are kept in, such as ``.sushidsp_package_digests.json``."""
        self._file_name = file_name

    @classmethod
    def for_module(cls, module: str) -> DigestRecord:
        """Return the record of *module*'s trees, kept in ``.<module>_package_digests.json``.

        Args:
            module: The lower-case module name, such as ``sushidsp``.
        """
        return cls(f".{module}{K_DIGESTS_SUFFIX}")

    def read(self, tree: Path) -> dict[str, str] | None:
        """Return the digests written into *tree*, or None when there is no valid file."""
        try:
            found = json.loads((tree / self._file_name).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if not isinstance(found, dict):
            return None
        if not all(isinstance(key, str) and isinstance(value, str) for key, value in found.items()):
            return None
        return found

    def save(self, tree: Path, digests: Mapping[str, str]) -> None:
        """Write *digests* into *tree*, making the folder when it is not there."""
        tree.mkdir(parents=True, exist_ok=True)
        (tree / self._file_name).write_text(json.dumps(dict(sorted(digests.items()))),
                                            encoding="utf-8")
