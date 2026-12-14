# proof.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Evaluates conservative proof predicates over a RepoIndex without disk I/O."""

from __future__ import annotations

import fnmatch
from collections.abc import Iterator, Mapping, Sequence
from pathlib import PurePosixPath

from sushicore.tools.unlinked.model import (
    FileEntry,
    GlobRule,
    PythonPrivateDef,
    RepoIndex,
)


def _match_pattern(candidate: str, pattern: str) -> bool:
    """Reports whether a POSIX relative path matches a glob pattern, including zero-depth **."""
    if fnmatch.fnmatchcase(candidate, pattern):
        return True
    if "**/" in pattern and fnmatch.fnmatchcase(candidate, pattern.replace("**/", "")):
        return True
    return False


def is_glob_matched(rel_path: str, globs: Sequence[GlobRule]) -> bool:
    """Reports whether any collected build or config glob covers rel_path."""
    for rule in globs:
        if rule.base_dir:
            prefix = rule.base_dir + "/"
            if not rel_path.startswith(prefix):
                continue
            candidate = rel_path[len(prefix):]
        else:
            candidate = rel_path
        if _match_pattern(candidate, rule.pattern):
            return True
    return False


def is_in_opaque_dir(rel_path: str, opaque_dirs: frozenset[str]) -> bool:
    """Reports whether rel_path sits inside a directory marked opaque by dynamic discovery."""
    if "" in opaque_dirs:
        return True
    return any(rel_path.startswith(folder + "/") for folder in opaque_dirs)


def is_referenced_externally(
    self_ids: frozenset[int],
    tokens: Sequence[str],
    seen_in: Mapping[str, int],
) -> bool:
    """Reports whether any alias token appeared in a file outside self_ids."""
    for token in tokens:
        owner = seen_in.get(token)
        if owner is not None and owner not in self_ids:
            return True
    return False


def _self_ids(entry: FileEntry, id_by_path: Mapping[str, int]) -> frozenset[int]:
    """Returns the file's own ID plus its sibling .meta file's ID when present."""
    meta_id = id_by_path.get(entry.rel_path + ".meta")
    if meta_id is not None:
        return frozenset({entry.file_id, meta_id})
    return frozenset({entry.file_id})


def _is_doc_path(rel_path: str) -> bool:
    """Reports whether a path is a Markdown documentation page under docs/."""
    return rel_path.startswith("docs/") and rel_path.endswith(".md")


def _all_directories(files: Sequence[FileEntry]) -> frozenset[str]:
    """Returns every repository-relative directory that contains at least one file."""
    dirs: set[str] = set()
    for entry in files:
        for parent in PurePosixPath(entry.rel_path).parents:
            as_posix = parent.as_posix()
            if as_posix != ".":
                dirs.add(as_posix)
    return frozenset(dirs)


def unlinked_files(index: RepoIndex) -> Iterator[FileEntry]:
    """Yields non-doc, non-root files that have zero external references and no matching glob."""
    id_by_path = {entry.rel_path: entry.file_id for entry in index.files}
    for entry in index.files:
        if entry.file_id in index.roots or _is_doc_path(entry.rel_path):
            continue
        if index.unity_binary_scenes and entry.rel_path.startswith("Assets/"):
            continue
        if is_in_opaque_dir(entry.rel_path, index.opaque_dirs):
            continue
        if is_glob_matched(entry.rel_path, index.globs):
            continue
        tokens = index.aliases.get(entry.file_id, ())
        if is_referenced_externally(_self_ids(entry, id_by_path), tokens, index.seen_in):
            continue
        yield entry


def unlinked_docs(index: RepoIndex) -> Iterator[FileEntry]:
    """Yields non-root Markdown docs under docs/ that no other file references."""
    id_by_path = {entry.rel_path: entry.file_id for entry in index.files}
    for entry in index.files:
        if entry.file_id in index.roots or not _is_doc_path(entry.rel_path):
            continue
        if is_in_opaque_dir(entry.rel_path, index.opaque_dirs):
            continue
        if is_glob_matched(entry.rel_path, index.globs):
            continue
        tokens = index.aliases.get(entry.file_id, ())
        if is_referenced_externally(_self_ids(entry, id_by_path), tokens, index.seen_in):
            continue
        yield entry


def orphan_unity_metas(index: RepoIndex) -> Iterator[FileEntry]:
    """Yields Unity .meta files whose target file and target folder do not exist."""
    all_paths = {entry.rel_path for entry in index.files}
    all_dirs = _all_directories(index.files)
    for entry in index.files:
        if not entry.rel_path.endswith(".meta"):
            continue
        target = entry.rel_path[:-len(".meta")]
        if target not in all_paths and target not in all_dirs:
            yield entry


K_CPP_HEADER_EXTS = frozenset({".hpp", ".h", ".hxx", ".hh"})
K_TEST_DOUBLE_PREFIXES = ("memory_", "recording_", "fake_", "stub_", "mock_", "null_", "noop_")


def _external_prod_includers(entry: FileEntry, index: RepoIndex) -> frozenset[str]:
    """Returns production C++ files that #include this header, excluding itself and its paired .cpp."""
    posix = PurePosixPath(entry.rel_path)
    includers = index.prod_cpp_includers.get(posix.name, frozenset())
    return frozenset(
        path for path in includers
        if path != entry.rel_path and PurePosixPath(path).stem != posix.stem
    )


def _is_checked_cpp_header(entry: FileEntry, is_closed_repo: bool) -> bool:
    """Reports whether a C++ header is in closed scope for include-graph unlinked checking."""
    rel = entry.rel_path
    posix = PurePosixPath(rel)
    if posix.suffix.lower() not in K_CPP_HEADER_EXTS:
        return False
    if "umbrella" in rel.lower() or rel.startswith(("tests/", "examples/", "benchmarks/")) or "/tests/" in rel:
        return False
    if is_closed_repo and rel.startswith("modules/"):
        return True
    return rel.startswith("source/") or "/source/" in rel or "/detail/" in rel


def unlinked_cpp_headers(index: RepoIndex) -> Iterator[FileEntry]:
    """Yields closed-scope C++ headers included by no external production file and no test file."""
    for entry in index.files:
        if not _is_checked_cpp_header(entry, index.is_closed_repo):
            continue
        if is_in_opaque_dir(entry.rel_path, index.opaque_dirs):
            continue
        if is_glob_matched(entry.rel_path, index.globs):
            continue
        if _external_prod_includers(entry, index):
            continue
        if index.test_cpp_includers.get(PurePosixPath(entry.rel_path).name):
            continue
        yield entry


def unwired_cpp_headers(index: RepoIndex) -> Iterator[FileEntry]:
    """Yields non-test-double C++ headers under modules/ included only by tests and never production."""
    for entry in index.files:
        rel = entry.rel_path
        posix = PurePosixPath(rel)
        if not rel.startswith("modules/") or posix.suffix.lower() not in K_CPP_HEADER_EXTS:
            continue
        if "umbrella" in rel.lower() or posix.stem.startswith(K_TEST_DOUBLE_PREFIXES):
            continue
        if _external_prod_includers(entry, index):
            continue
        if index.test_cpp_includers.get(posix.name):
            yield entry


def unused_python_privates(index: RepoIndex) -> Iterator[PythonPrivateDef]:
    """Yields module-private Python definitions that appear in no other file."""
    for candidate in index.python_privates:
        owner = index.seen_in.get(candidate.name)
        if owner is None or owner == candidate.file_id:
            yield candidate
