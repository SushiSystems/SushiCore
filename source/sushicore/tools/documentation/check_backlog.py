# check_backlog.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Checks docs/backlog/ against the backlog format of the documentation skill, through the tooling package.

Usage: python -m sushicore.tools.documentation.check_backlog [repository root] [--report] [--rule NAME]

The rules are those of `backlog check` in the tooling package's backlog module, the tool that writes the store.
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType


from sushicore.tools.checking.checker import Checker, Issue, run  # noqa: E402
from sushicore.tools.documentation.tooling_bridge import load, missing  # noqa: E402

K_BACKLOG = Path("docs/backlog")


@dataclass(frozen=True, slots=True)
class Repository:
    """Holds the root of one repository and what `backlog check` found in its store.

    *faults* is None when the store was not checked because the tooling package could not be loaded.
    """

    root: Path
    has_backlog: bool = False
    faults: tuple[Issue, ...] | None = None


def read(root: Path, load_module: Callable[[str, Path], ModuleType | None] = load) -> Repository:
    """Returns one repository with its store checked.

    *load_module* loads a module of the tooling package by name and root; it defaults to the bridge.
    """
    if not (root / K_BACKLOG).is_dir():
        return Repository(root)
    backlog = load_module("backlog", root)
    if backlog is None:
        return Repository(root, has_backlog=True)
    found = backlog.check_backlog(backlog.BacklogStore(root))
    return Repository(root, True, tuple(Issue(fault.path, fault.line, fault.message) for fault in found))


def collect(paths: list[Path]) -> Iterable[Repository]:
    """Returns each given folder that holds a docs/ tree."""
    return [read(path) for path in paths if (path / "docs").is_dir()]


def rule_backlog(repository: Repository) -> Iterator[Issue]:
    """Yields each fault `backlog check` finds, or one issue when the tooling package cannot be loaded."""
    if not repository.has_backlog:
        return
    if repository.faults is None:
        yield missing(repository.root / "docs", "backlog")
        return
    yield from repository.faults


K_CHECKER = Checker(
    description="Checks the backlog in docs/backlog/ through the tooling package.",
    collect=collect,
    rules={"rule_backlog": rule_backlog},
)

if __name__ == "__main__":
    sys.exit(run(K_CHECKER))
