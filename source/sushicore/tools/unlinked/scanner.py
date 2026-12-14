# scanner.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Builds a RepoIndex in one streaming pass over a FileSource and active adapters."""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path, PurePosixPath

from sushicore.tools.unlinked.model import (
    K_MULTI_FILE,
    FileEntry,
    GlobRule,
    PythonPrivateDef,
    RepoIndex,
)
from sushicore.tools.unlinked.protocols import EcosystemAdapter, FileSource
from sushicore.tools.unlinked.vendored import is_vendored_path

K_TOKEN_RE = re.compile(
    r"[A-Za-z0-9_./\\-]+\.[A-Za-z][A-Za-z0-9_]*"
    r"|[A-Za-z0-9_]+(?:-[A-Za-z0-9_]+)+"
    r"|[0-9a-fA-F]{32}"
    r"|[A-Za-z_][A-Za-z0-9_]{1,}",
)
K_UNITY_SCENE_EXTS = frozenset({".unity", ".prefab"})
K_CPP_SCAN_EXTS = frozenset({".hpp", ".h", ".hxx", ".hh", ".cpp", ".cc", ".cxx", ".c", ".cu", ".inl"})
K_CPP_INCLUDE_RE = re.compile(r'^\s*#\s*include\s+["<]([^">]+)[">]', re.MULTILINE)
K_SKIP_SCAN_PREFIXES = ("docs/archive/", "docs/agent/", "docs/backlog/", "docs/design/")
K_SKIP_SCAN_NAMES = frozenset({"Cargo.lock", "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "CHANGELOG.md"})
K_SKIP_SCAN_PATHS = frozenset({"tools/known_findings.toml"})


def extract_tokens(chunk: str) -> set[str]:
    """Extracts identifier, slug, GUID and normalized dotted/path tokens in one regex pass."""
    tokens: set[str] = set()
    for raw in K_TOKEN_RE.findall(chunk):
        if "." in raw:
            normalized = raw.replace("\\", "/").lstrip("./")
            if normalized:
                tokens.add(normalized)
                name = normalized.rsplit("/", 1)[-1] if "/" in normalized else normalized
                tokens.add(name)
                for part in normalized.replace("/", ".").split("."):
                    if len(part) >= 2:
                        tokens.add(part)
        else:
            tokens.add(raw)
    return tokens


def _record_tokens(seen_in: dict[str, int], file_id: int, tokens: set[str]) -> None:
    """Updates the 2-state inverted index for tokens observed in one file."""
    for token in tokens:
        previous = seen_in.get(token)
        if previous is None:
            seen_in[token] = file_id
        elif previous != file_id:
            seen_in[token] = K_MULTI_FILE


def _base_aliases(rel_path: str) -> tuple[str, ...]:
    """Returns default path, basename and stem lookup tokens for a file."""
    posix = PurePosixPath(rel_path)
    candidates = [rel_path, posix.name]
    if posix.stem and posix.stem != posix.name:
        candidates.append(posix.stem)
    return tuple(dict.fromkeys(candidates))


def _record_cpp_includes(
    rel_path: str,
    text: str,
    prod_includers: dict[str, set[str]],
    test_includers: dict[str, set[str]],
) -> None:
    """Records #include basenames from a C++ file into production or test includer sets."""
    if "umbrella" in rel_path.lower():
        return
    target = test_includers if (rel_path.startswith("tests/") or "/tests/" in rel_path) else prod_includers
    for match in K_CPP_INCLUDE_RE.finditer(text):
        included = match.group(1).replace("\\", "/")
        basename = included.rsplit("/", 1)[-1]
        if basename:
            target.setdefault(basename, set()).add(rel_path)


def build_index(
    root: Path,
    source: FileSource,
    adapters: Sequence[EcosystemAdapter],
    extra_roots: Sequence[str] = (),
    is_closed_repo: bool = False,
) -> RepoIndex:
    """Scans a repository in one pass and returns its RepoIndex."""
    rel_paths = source.list_paths()
    all_paths = frozenset(rel_paths)
    active = tuple(adapter for adapter in adapters if adapter.detect(all_paths))

    entries: list[FileEntry] = []
    id_by_path: dict[str, int] = {rel_path: idx for idx, rel_path in enumerate(rel_paths)}
    seen_in: dict[str, int] = {}
    root_ids: set[int] = set()
    aliases_by_path: dict[str, list[str]] = {rel_path: list(_base_aliases(rel_path)) for rel_path in rel_paths}
    globs: list[GlobRule] = [GlobRule("", pattern) for pattern in extra_roots]
    opaque: set[str] = set()
    python_privates: list[PythonPrivateDef] = []
    prod_cpp_includers: dict[str, set[str]] = {}
    test_cpp_includers: dict[str, set[str]] = {}
    unity_binary_scenes = False

    for file_id, rel_path in enumerate(rel_paths):
        binary = source.is_binary(rel_path)
        entry = FileEntry(file_id, rel_path, source.abs_path(rel_path), binary)
        entries.append(entry)

        suffix = PurePosixPath(rel_path).suffix.lower()
        if binary and suffix in K_UNITY_SCENE_EXTS:
            unity_binary_scenes = True

        if any(adapter.is_root(entry, all_paths) for adapter in active):
            root_ids.add(file_id)

        skip_body = (
            rel_path.startswith(K_SKIP_SCAN_PREFIXES)
            or rel_path in K_SKIP_SCAN_PATHS
            or PurePosixPath(rel_path).name in K_SKIP_SCAN_NAMES
            or is_vendored_path(rel_path)
        )
        small_text: str | None = None
        file_tokens: set[str] = set()
        if not binary and not skip_body:
            small_text = source.read_small_text(rel_path)
            if small_text is not None:
                file_tokens.update(extract_tokens(small_text))
                if suffix in K_CPP_SCAN_EXTS:
                    _record_cpp_includes(rel_path, small_text, prod_cpp_includers, test_cpp_includers)
            else:
                for chunk in source.iter_chunks(rel_path):
                    file_tokens.update(extract_tokens(chunk))
                    if suffix in K_CPP_SCAN_EXTS:
                        _record_cpp_includes(rel_path, chunk, prod_cpp_includers, test_cpp_includers)
            _record_tokens(seen_in, file_id, file_tokens)

        for adapter in active:
            for target_path, token in adapter.aliases_of(entry, small_text):
                if target_path in aliases_by_path and token:
                    aliases_by_path[target_path].append(token)
            if small_text is not None:
                globs.extend(adapter.extract_globs(entry, small_text))
                opaque.update(adapter.opaque_dirs(entry, small_text))
                python_privates.extend(adapter.extract_python_privates(entry, small_text))

    aliases = {
        id_by_path[rel_path]: tuple(dict.fromkeys(tok for tok in tokens if tok))
        for rel_path, tokens in aliases_by_path.items()
    }

    return RepoIndex(
        root=root,
        files=tuple(entries),
        seen_in=seen_in,
        roots=frozenset(root_ids),
        aliases=aliases,
        globs=tuple(dict.fromkeys(globs)),
        opaque_dirs=frozenset(opaque),
        python_privates=tuple(python_privates),
        prod_cpp_includers={name: frozenset(paths) for name, paths in prod_cpp_includers.items()},
        test_cpp_includers={name: frozenset(paths) for name, paths in test_cpp_includers.items()},
        is_closed_repo=is_closed_repo,
        unity_binary_scenes=unity_binary_scenes,
    )
