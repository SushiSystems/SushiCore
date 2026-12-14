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
    K_KNOWN_FINDINGS_FILE,
    K_MULTI_FILE,
    FileEntry,
    GlobRule,
    RepoIndex,
)
from sushicore.tools.unlinked.protocols import EcosystemAdapter, FactCollector, FileSource
from sushicore.tools.unlinked.vendored import is_vendored_path

K_TOKEN_RE = re.compile(
    r"[A-Za-z0-9_./\\-]+\.[A-Za-z][A-Za-z0-9_]*"
    r"|[A-Za-z0-9_]+(?:-[A-Za-z0-9_]+)+"
    r"|[0-9a-fA-F]{32}"
    r"|[A-Za-z_][A-Za-z0-9_]{1,}",
)
K_SKIP_SCAN_PREFIXES = ("docs/archive/", "docs/agent/", "docs/backlog/", "docs/design/")
K_SKIP_SCAN_NAMES = frozenset({"Cargo.lock", "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "CHANGELOG.md"})
K_SKIP_SCAN_PATHS = frozenset({K_KNOWN_FINDINGS_FILE})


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




def _is_body_skipped(rel_path: str) -> bool:
    """Reports whether a file's text is left unread: lock files, the changelog, records and vendored code."""
    return (
        rel_path.startswith(K_SKIP_SCAN_PREFIXES)
        or rel_path in K_SKIP_SCAN_PATHS
        or PurePosixPath(rel_path).name in K_SKIP_SCAN_NAMES
        or is_vendored_path(rel_path)
    )


def build_index(
    root: Path,
    source: FileSource,
    adapters: Sequence[EcosystemAdapter],
    collectors: Sequence[FactCollector] = (),
    extra_roots: Sequence[str] = (),
    is_closed_repo: bool = False,
) -> RepoIndex:
    """Scans a repository in one pass, feeding each file to the adapters and collectors, and returns its RepoIndex."""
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

    for file_id, rel_path in enumerate(rel_paths):
        binary = source.is_binary(rel_path)
        entry = FileEntry(file_id, rel_path, source.abs_path(rel_path), binary)
        entries.append(entry)

        if any(adapter.is_root(entry, all_paths) for adapter in active):
            root_ids.add(file_id)

        small_text: str | None = None
        if binary or _is_body_skipped(rel_path):
            for collector in collectors:
                collector.observe(entry, None, True)
        else:
            file_tokens: set[str] = set()
            small_text = source.read_small_text(rel_path)
            if small_text is not None:
                file_tokens.update(extract_tokens(small_text))
                for collector in collectors:
                    collector.observe(entry, small_text, True)
            else:
                for chunk in source.iter_chunks(rel_path):
                    file_tokens.update(extract_tokens(chunk))
                    for collector in collectors:
                        collector.observe(entry, chunk, False)
            _record_tokens(seen_in, file_id, file_tokens)

        for adapter in active:
            for target_path, token in adapter.aliases_of(entry, small_text):
                if target_path in aliases_by_path and token:
                    aliases_by_path[target_path].append(token)
            if small_text is not None:
                globs.extend(adapter.extract_globs(entry, small_text))
                opaque.update(adapter.opaque_dirs(entry, small_text))

    facts = {collector.key: collector.facts() for collector in collectors}
    kept: set[str] = set()
    for found in facts.values():
        opaque.update(found.opaque_dirs)
        kept.update(found.kept_paths)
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
        facts=facts,
        kept_paths=frozenset(kept),
        is_closed_repo=is_closed_repo,
    )
