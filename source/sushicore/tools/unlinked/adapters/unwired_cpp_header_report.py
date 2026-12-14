# unwired_cpp_header_report.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reports C++ headers under modules/ that only tests include."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import PurePosixPath
from typing import final

from sushicore.tools.unlinked.adapters.cpp_include_collector import (
    K_CPP_HEADER_EXTS,
    external_production_includers,
    include_graph_of,
)
from sushicore.tools.unlinked.model import Finding, RepoIndex

K_TEST_DOUBLE_PREFIXES = ("memory_", "recording_", "fake_", "stub_", "mock_", "null_", "noop_")


@final
class UnwiredCppHeaderReport:
    """Reports a header under modules/ that only tests include, test doubles left out."""

    @property
    def name(self) -> str:
        """Names the report."""
        return "report_unwired_cpp_header"

    def findings(self, index: RepoIndex) -> Iterator[Finding]:
        """Yields one finding per such header."""
        graph = include_graph_of(index)
        for entry in index.files:
            posix = PurePosixPath(entry.rel_path)
            if not entry.rel_path.startswith("modules/") or posix.suffix.lower() not in K_CPP_HEADER_EXTS:
                continue
            if "umbrella" in entry.rel_path.lower() or posix.stem.startswith(K_TEST_DOUBLE_PREFIXES):
                continue
            if external_production_includers(entry, graph):
                continue
            if graph.tests.get(posix.name):
                yield Finding(entry.abs_path, 1,
                              "unwired C++ header: included only by tests, never by production code")
