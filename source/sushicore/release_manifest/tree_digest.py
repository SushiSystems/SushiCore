# tree_digest.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Hashes the files of a release tree and compares a tree with recorded digests."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable
from pathlib import Path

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


def tree_problems(root: Path, recorded: Iterable[FileDigest],
                  skipped: Iterable[str] = ()) -> list[str]:
    """Returns one line per file of *root* that differs from *recorded*.

    A file is reported when it is missing, when its size or digest differs, and when the tree
    holds it and *recorded* does not.

    Args:
        skipped: Paths under *root* that *recorded* does not cover, such as the manifest itself.
    """
    expected = {entry.path: entry for entry in recorded}
    found = {entry.path: entry for entry in digest_tree(root, skipped)}
    problems = [f"{path}: missing" for path in sorted(expected.keys() - found.keys())]
    problems += [f"{path}: not named by the manifest"
                 for path in sorted(found.keys() - expected.keys())]
    problems += [f"{path}: changed" for path in sorted(expected.keys() & found.keys())
                 if expected[path] != found[path]]
    return problems
