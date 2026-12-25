# check_docs_follow.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Checks that each commit after K_DOCS_FOLLOW_SINCE updates the pages that describe its changes.

Usage: python -m sushicore.tools.documentation.check_docs_follow [repository root] [--report] [--rule NAME]
A page that falls behind needs a `Docs: <page> unchanged (<reason>)` line in the message.
"""

from __future__ import annotations

import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path


from sushicore.tools.checking.checker import Checker, Issue, run  # noqa: E402
from sushicore.tools.documentation import docs_follow  # noqa: E402
from sushicore.tools.documentation.docs_follow import Follow  # noqa: E402
from sushicore.tools.documentation.follow_history import follows_since  # noqa: E402


@dataclass(frozen=True, slots=True)
class CommitFollow:
    """Holds one commit to check as values: the root it lies in, its hash and what it presents."""

    root: Path
    sha: str
    follow: Follow


def rule_pages_follow(subject: CommitFollow) -> Iterator[Issue]:
    """Yields an issue for each page that describes a changed path of the commit and is left alone."""
    for problem in docs_follow.page_problems(subject.follow):
        yield Issue(subject.root / f"commit-{subject.sha[:9]}", 1, problem)


def collect(paths: list[Path]) -> list[CommitFollow]:
    """Returns each commit after the base below each given root, oldest first, read into values."""
    base = docs_follow.K_SINCE
    return [CommitFollow(commit.root, commit.sha, follow)
            for root in paths if root.is_dir() and base
            for commit, follow in follows_since(root, base)]


K_CHECKER = Checker(
    description="Check that each commit updates the pages that describe what it changes.",
    collect=collect,
    rules={"rule_pages_follow": rule_pages_follow},
)

if __name__ == "__main__":
    sys.exit(run(K_CHECKER))
