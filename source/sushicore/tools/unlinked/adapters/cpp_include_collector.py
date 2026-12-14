# cpp_include_collector.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Gathers the C++ include graph while the scan reads each file once."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import final

from sushicore.tools.unlinked.model import FileEntry, RepoIndex, StackFacts

K_FACTS_KEY = "cpp_includes"
K_CPP_SCAN_EXTS = frozenset({".hpp", ".h", ".hxx", ".hh", ".cpp", ".cc", ".cxx", ".c", ".cu", ".inl"})
K_CPP_HEADER_EXTS = frozenset({".hpp", ".h", ".hxx", ".hh"})
K_CPP_INCLUDE_RE = re.compile(r'^\s*#\s*include\s+["<]([^">]+)[">]', re.MULTILINE)


@final
@dataclass(frozen=True, slots=True)
class IncludeGraph:
    """Holds, per included basename, the production files and the test files that include it."""

    production: Mapping[str, frozenset[str]]
    tests: Mapping[str, frozenset[str]]


def is_test_path(rel_path: str) -> bool:
    """Reports whether a path lies in a tests folder."""
    return rel_path.startswith("tests/") or "/tests/" in rel_path


@final
class IncludeCollector:
    """Records the #include basenames of every C++ file the scan reads."""

    def __init__(self) -> None:
        """Starts with no includes recorded."""
        self._production: dict[str, set[str]] = {}
        self._tests: dict[str, set[str]] = {}

    @property
    def key(self) -> str:
        """Names the include graph in RepoIndex.facts."""
        return K_FACTS_KEY

    def observe(self, entry: FileEntry, text: str | None, is_whole: bool) -> None:
        """Records the includes of a C++ file or chunk; an umbrella header counts as no includer."""
        rel_path = entry.rel_path
        if text is None or PurePosixPath(rel_path).suffix.lower() not in K_CPP_SCAN_EXTS:
            return
        if "umbrella" in rel_path.lower():
            return
        target = self._tests if is_test_path(rel_path) else self._production
        for match in K_CPP_INCLUDE_RE.finditer(text):
            basename = match.group(1).replace("\\", "/").rsplit("/", 1)[-1]
            if basename:
                target.setdefault(basename, set()).add(rel_path)

    def facts(self) -> StackFacts:
        """Returns the include graph."""
        return StackFacts(data=IncludeGraph(
            production={name: frozenset(paths) for name, paths in self._production.items()},
            tests={name: frozenset(paths) for name, paths in self._tests.items()},
        ))


def include_graph_of(index: RepoIndex) -> IncludeGraph:
    """Returns the index's include graph, empty when the collector did not run."""
    found = index.facts_of(K_FACTS_KEY)
    return found if isinstance(found, IncludeGraph) else IncludeGraph({}, {})


def external_production_includers(entry: FileEntry, graph: IncludeGraph) -> frozenset[str]:
    """Returns production C++ files that include this header, leaving out itself and its paired source."""
    posix = PurePosixPath(entry.rel_path)
    includers = graph.production.get(posix.name, frozenset())
    return frozenset(
        path for path in includers
        if path != entry.rel_path and PurePosixPath(path).stem != posix.stem
    )
