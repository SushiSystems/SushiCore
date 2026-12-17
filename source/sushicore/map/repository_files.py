# repository_files.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Lists and reads the files of a repository on disk."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Protocol, final


K_SKIPPED_FOLDERS = frozenset(
    {".git", "build", "_deps", "node_modules", ".venv", "venv", "__pycache__", "dist"}
)


class RepositoryFiles(Protocol):
    """Gives the dependency map the files of one repository."""

    def paths(self) -> list[str]:
        """Returns every file as a repository-relative path with `/` separators, sorted."""
        ...

    def read(self, path: str) -> str:
        """Returns the text of *path*; bytes that are not UTF-8 are replaced."""
        ...


@final
class DiskRepositoryFiles:
    """Reads a working tree, leaving out what git ignores when the tree is a git repository."""

    def __init__(self, root: Path) -> None:
        """Keeps *root*, the top folder of the repository."""
        self._root = root

    def paths(self) -> list[str]:
        """Returns the tracked and the untracked, unignored files that exist on disk."""
        listed = self._from_git()
        if listed is None:
            listed = self._from_walk()
        return sorted(path for path in listed if (self._root / path).is_file())

    def read(self, path: str) -> str:
        """Returns the text of *path*; bytes that are not UTF-8 are replaced."""
        return (self._root / path).read_text(encoding="utf-8", errors="replace")

    def _from_git(self) -> list[str] | None:
        """Returns git's own listing of the tree, or None when git cannot give one."""
        command = ["git", "-C", str(self._root), "ls-files", "-z",
                   "--cached", "--others", "--exclude-standard"]
        try:
            result = subprocess.run(command, capture_output=True, check=False)
        except FileNotFoundError:
            return None
        if result.returncode != 0:
            return None
        return sorted(set(result.stdout.decode("utf-8", errors="replace").split("\0")) - {""})

    def _from_walk(self) -> list[str]:
        """Returns the files under the root, without build output and dependency folders."""
        found: list[str] = []
        for folder, names, files in os.walk(self._root):
            names[:] = [name for name in names if name not in K_SKIPPED_FOLDERS]
            relative = Path(folder).relative_to(self._root)
            found.extend((relative / name).as_posix() for name in files)
        return found
