# tree_digest.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Hashes the files of a release tree and compares a tree with recorded digests."""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Iterable
from pathlib import Path

from .errors import FileDifference, FileProblem
from .file_digest import FileDigest

K_READ_BYTES = 1 << 20


def digest_file(path: Path) -> str:
    """Returns the SHA-256 of the bytes of *path* as lower-case hexadecimal."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(K_READ_BYTES):
            digest.update(chunk)
    return digest.hexdigest()


def digest_tree(root: Path, skipped: Iterable[str] = ()) -> tuple[FileDigest, ...]:
    """Returns the digest of every file under *root*, sorted by path.

    Args:
        skipped: Paths under *root*, with `/` separators, left out of the result.
    """
    left_out = set(skipped)
    entries = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        if relative in left_out:
            continue
        entries.append(FileDigest(relative, digest_file(path), path.stat().st_size))
    return tuple(sorted(entries, key=lambda entry: entry.path))


def _excuses_nothing(path: str) -> bool:
    """Reports that no file outside the recorded ones is excused."""
    return False


def _is_changed(path: Path, entry: FileDigest) -> bool:
    """Reports whether the file at *path* differs in size or digest from *entry*."""
    return path.stat().st_size != entry.size or digest_file(path) != entry.sha256


def tree_differences(root: Path, recorded: Iterable[FileDigest], skipped: Iterable[str] = (),
                     excused: Callable[[str], bool] = _excuses_nothing,
                     ) -> tuple[FileProblem, ...]:
    """Returns each file of *root* that differs from *recorded*, as data.

    Missing files come first, then unnamed ones, then changed ones, each sorted by path. Only
    recorded files are hashed, and a recorded file is compared whatever *excused* says of it.

    Args:
        skipped: Paths under *root* that *recorded* does not cover, such as the manifest itself.
        excused: Reports whether a file *recorded* does not name may be in the tree.
    """
    expected = {entry.path: entry for entry in recorded}
    left_out = set(skipped)
    present: dict[str, Path] = {}
    unnamed: list[str] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        if relative in left_out:
            continue
        if relative in expected:
            present[relative] = path
        elif not excused(relative):
            unnamed.append(relative)
    missing = sorted(expected.keys() - present.keys())
    changed = [relative for relative in sorted(present)
               if _is_changed(present[relative], expected[relative])]
    return (*(FileProblem(relative, FileDifference.MISSING) for relative in missing),
            *(FileProblem(relative, FileDifference.UNNAMED) for relative in sorted(unnamed)),
            *(FileProblem(relative, FileDifference.CHANGED) for relative in changed))


def tree_problems(root: Path, recorded: Iterable[FileDigest],
                  skipped: Iterable[str] = ()) -> list[str]:
    """Returns one line per file of *root* that differs from *recorded*.

    A file is reported when it is missing, when its size or digest differs, and when the tree
    holds it and *recorded* does not.

    Args:
        skipped: Paths under *root* that *recorded* does not cover, such as the manifest itself.
    """
    return [problem.describe() for problem in tree_differences(root, recorded, skipped)]
