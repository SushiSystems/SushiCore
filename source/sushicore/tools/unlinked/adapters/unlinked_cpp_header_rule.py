# unlinked_cpp_header_rule.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reports closed-scope C++ headers that no other production file and no test includes."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import PurePosixPath
from typing import final

from sushicore.tools.unlinked.adapters.cpp_include_collector import (
    K_CPP_HEADER_EXTS,
    external_production_includers,
    include_graph_of,
    is_test_path,
)
from sushicore.tools.unlinked.matching import is_glob_matched, is_in_opaque_dir
from sushicore.tools.unlinked.model import FileEntry, Finding, RepoIndex


def _is_checked_header(entry: FileEntry, is_closed_repo: bool) -> bool:
    """Reports whether a C++ header is in closed scope for include-graph checking."""
    rel = entry.rel_path
    if PurePosixPath(rel).suffix.lower() not in K_CPP_HEADER_EXTS:
        return False
    if "umbrella" in rel.lower() or rel.startswith(("examples/", "benchmarks/")) or is_test_path(rel):
        return False
    if is_closed_repo and rel.startswith("modules/"):
        return True
    return rel.startswith("source/") or "/source/" in rel or "/detail/" in rel


@final
class UnlinkedCppHeaderRule:
    """Reports a closed-scope C++ header that no other production file and no test includes."""

    @property
    def name(self) -> str:
        """Names the rule."""
        return "rule_unlinked_cpp_header"

    def findings(self, index: RepoIndex) -> Iterator[Finding]:
        """Yields one finding per such header."""
        graph = include_graph_of(index)
        for entry in index.files:
            if not _is_checked_header(entry, index.is_closed_repo):
                continue
            if is_in_opaque_dir(entry.rel_path, index.opaque_dirs):
                continue
            if is_glob_matched(entry.rel_path, index.globs):
                continue
            if external_production_includers(entry, graph):
                continue
            if graph.tests.get(PurePosixPath(entry.rel_path).name):
                continue
            yield Finding(entry.abs_path, 1,
                          f"unlinked C++ header: no production or test file includes {entry.rel_path}")
