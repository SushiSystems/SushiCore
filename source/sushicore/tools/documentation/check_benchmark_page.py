# check_benchmark_page.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Checks the order of the sections of a repository's benchmark page.

Usage: python -m sushicore.tools.documentation.check_benchmark_page [repository root] [--rule NAME]
"""

from __future__ import annotations

import sys
from collections.abc import Iterable, Iterator
from pathlib import Path

from sushicore.tools.checking.checker import Checker, Issue, run
from sushicore.tools.checking.ignored_paths import drop_ignored
from sushicore.tools.checking.source_file import SourceFile, read_files
from sushicore.tools.documentation.design_status import section_names

K_BENCHMARKS_PAGE = Path("docs/reference/BENCHMARKS.md")
#: The sections of the benchmark page, in the order recorded-results.md of `performance` gives them.
K_BENCHMARK_SECTIONS = ("Summary", "Reproduce", "Test bed", "Method", "Results", "Known gaps")


def rule_benchmark_sections(page: SourceFile) -> Iterator[Issue]:
    """Yields an issue for each section of the benchmark page that comes after one it precedes."""
    last = 0
    for number, name in section_names(page.text):
        if name not in K_BENCHMARK_SECTIONS:
            continue
        at = K_BENCHMARK_SECTIONS.index(name)
        if at < last:
            yield Issue(
                page.path, number,
                f"'{name}' comes before '{K_BENCHMARK_SECTIONS[last]}': {', '.join(K_BENCHMARK_SECTIONS)}",
            )
        else:
            last = at


def collect(paths: list[Path]) -> Iterable[SourceFile]:
    """Returns the benchmark page of each given folder that holds one git does not ignore."""
    return [
        page
        for root in paths
        for page in read_files(drop_ignored(root, [root / K_BENCHMARKS_PAGE]), Path.is_file)
    ]


K_CHECKER = Checker(
    description="Checks the order of the benchmark page's sections.",
    collect=collect,
    rules={"rule_benchmark_sections": rule_benchmark_sections},
)

if __name__ == "__main__":
    sys.exit(run(K_CHECKER))
