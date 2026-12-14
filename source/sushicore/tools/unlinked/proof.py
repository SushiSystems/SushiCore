# proof.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Evaluates the stack-free proofs, an unlinked file and an unlinked docs page, over a RepoIndex."""

from __future__ import annotations

from collections.abc import Iterator, Mapping

from sushicore.tools.unlinked.matching import (
    is_glob_matched,
    is_in_opaque_dir,
    is_referenced_externally,
)
from sushicore.tools.unlinked.model import FileEntry, RepoIndex


def _self_ids(entry: FileEntry, id_by_path: Mapping[str, int]) -> frozenset[int]:
    """Returns the file's own ID plus its sibling .meta file's ID when present."""
    meta_id = id_by_path.get(entry.rel_path + ".meta")
    if meta_id is not None:
        return frozenset({entry.file_id, meta_id})
    return frozenset({entry.file_id})


def _is_doc_path(rel_path: str) -> bool:
    """Reports whether a path is a Markdown documentation page under docs/."""
    return rel_path.startswith("docs/") and rel_path.endswith(".md")


def _is_kept(entry: FileEntry, index: RepoIndex, id_by_path: Mapping[str, int]) -> bool:
    """Reports whether a stack's facts, an opaque folder, a glob or a reference from another file keeps the entry."""
    if entry.rel_path in index.kept_paths or is_in_opaque_dir(entry.rel_path, index.opaque_dirs):
        return True
    if is_glob_matched(entry.rel_path, index.globs):
        return True
    tokens = index.aliases.get(entry.file_id, ())
    return is_referenced_externally(_self_ids(entry, id_by_path), tokens, index.seen_in)


def unlinked_files(index: RepoIndex) -> Iterator[FileEntry]:
    """Yields non-doc, non-root files that have zero external references and no matching glob."""
    id_by_path = {entry.rel_path: entry.file_id for entry in index.files}
    for entry in index.files:
        if entry.file_id in index.roots or _is_doc_path(entry.rel_path):
            continue
        if not _is_kept(entry, index, id_by_path):
            yield entry


def unlinked_docs(index: RepoIndex) -> Iterator[FileEntry]:
    """Yields non-root Markdown docs under docs/ that no other file references."""
    id_by_path = {entry.rel_path: entry.file_id for entry in index.files}
    for entry in index.files:
        if entry.file_id in index.roots or not _is_doc_path(entry.rel_path):
            continue
        if not _is_kept(entry, index, id_by_path):
            yield entry
