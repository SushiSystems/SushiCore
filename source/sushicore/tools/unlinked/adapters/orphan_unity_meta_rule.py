# orphan_unity_meta_rule.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reports Unity .meta files whose asset or folder exists neither in the repository nor on disk."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from pathlib import Path, PurePosixPath
from typing import final

from sushicore.tools.unlinked.model import FileEntry, Finding, RepoIndex


def _all_directories(files: Sequence[FileEntry]) -> frozenset[str]:
    """Returns every repository-relative directory that contains at least one file."""
    dirs: set[str] = set()
    for entry in files:
        for parent in PurePosixPath(entry.rel_path).parents:
            if parent.as_posix() != ".":
                dirs.add(parent.as_posix())
    return frozenset(dirs)


@final
class OrphanUnityMetaRule:
    """Reports a .meta file with no target; a git-ignored target present on disk counts as one."""

    def __init__(self, exists: Callable[[Path], bool] = Path.exists) -> None:
        """Takes the disk check, so a test can stand in for the file system."""
        self._exists = exists

    @property
    def name(self) -> str:
        """Names the rule."""
        return "rule_orphan_unity_meta"

    def findings(self, index: RepoIndex) -> Iterator[Finding]:
        """Yields one finding per orphan .meta file."""
        all_paths = {entry.rel_path for entry in index.files}
        all_dirs = _all_directories(index.files)
        for entry in index.files:
            if not entry.rel_path.endswith(".meta"):
                continue
            target = entry.rel_path[:-len(".meta")]
            if target in all_paths or target in all_dirs or self._exists(entry.abs_path.with_suffix("")):
                continue
            yield Finding(entry.abs_path, 1, f"orphan Unity meta: target of {entry.rel_path} does not exist")
