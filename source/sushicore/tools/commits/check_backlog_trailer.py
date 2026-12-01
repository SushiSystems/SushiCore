# check_backlog_trailer.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Checks that each commit after K_TRAILER_SINCE ends with a `Backlog:` line, from `commits`.

Usage: python -m sushicore.tools.commits.check_backlog_trailer [repository root] [--report] [--rule NAME]
The line is `Backlog: <ID>[, <ID>]` or `Backlog: none (<reason>)`; an ID is open in the parent or the commit.
An entry of a sibling repository is written `<repository> <ID>`.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path


from sushicore.tools import repo_settings as settings  # noqa: E402
from sushicore.tools.commits.backlog_ids import K_BACKLOG_FOLDER, ids_in, open_ids  # noqa: E402
from sushicore.tools.checking.checker import Checker, Issue, run  # noqa: E402
from sushicore.tools.commits.history import Commit, commits_since  # noqa: E402

K_SINCE: str = getattr(settings, "K_TRAILER_SINCE", "")
K_ID_PATTERN: str = getattr(settings, "K_BACKLOG_ID_PATTERN", r"(?:B|RW|KI)-[0-9]+")
K_TRAILER = re.compile(r"^Backlog:[ \t]*(.*?)[ \t]*$", re.MULTILINE)
K_NONE = re.compile(r"^none \(\s*(\S.*?)\s*\)$")
K_REPOSITORY = r"[A-Za-z0-9_.-]+"

SiblingLookup = Callable[[str, str], "bool | None"]


@dataclass(frozen=True, slots=True)
class TrailerCheck:
    """Holds one commit to judge: its repository, hash and message, the IDs open for it and the shape of an ID."""

    root: Path
    sha: str
    message: str
    known: frozenset[str]
    id_pattern: str


def trailer_value(message: str) -> str | None:
    """Returns the text after the last `Backlog:` of a message, or None when it has none."""
    found = K_TRAILER.findall(message)
    return found[-1] if found else None


def sibling_lookup(root: Path) -> SiblingLookup:
    """Returns a lookup of an entry in a sibling repository checked out beside *root*.

    The lookup answers None for a sibling that is not checked out, so its entries are taken on trust.
    """

    def look(repository: str, ident: str) -> bool | None:
        folder = root.resolve().parent / repository
        if not (folder / K_BACKLOG_FOLDER).is_dir():
            return None
        return ident in open_ids(folder, None)

    return look


def trailer_problems(
    message: str, known: frozenset[str], id_pattern: str, siblings: SiblingLookup | None = None,
) -> list[str]:
    """Returns what is wrong with the `Backlog:` line of a message; empty when it is right.

    *id_pattern* is the regular expression an ID must match in full. An item written
    `<repository> <ID>` names an entry of a sibling; it is judged by *siblings* when one is given
    and by its shape alone otherwise, as a run over history has no sibling as it was.
    """
    value = trailer_value(message)
    if value is None:
        return ["the message has no `Backlog:` line; write `Backlog: <ID>` or `Backlog: none (<reason>)`"]
    if value.startswith("none"):
        return [] if K_NONE.match(value) else ["`Backlog: none` needs its reason in brackets: `none (<reason>)`"]
    items = [item.strip() for item in value.split(",")]
    problems: list[str] = []
    for item in items:
        sibling = re.fullmatch(rf"({K_REPOSITORY})[ 	]+({id_pattern})", item)
        if sibling:
            if siblings is not None and siblings(sibling[1], sibling[2]) is False:
                problems.append(f"`Backlog:` names {item}, which is not an open entry of {sibling[1]}")
        elif not re.fullmatch(id_pattern, item):
            problems.append(f"`Backlog:` names {item!r}, which is not a backlog ID")
        elif item not in known:
            problems.append(f"`Backlog:` names {item}, which is not an entry open at the parent or in this commit")
    return problems


def _check_of(commit: Commit) -> TrailerCheck:
    """Returns a commit with the IDs open at its parent and in itself, read from git."""
    known = open_ids(commit.root, commit.parent) | open_ids(commit.root, commit.sha)
    return TrailerCheck(commit.root, commit.sha, commit.message, known, K_ID_PATTERN)


def collect(paths: list[Path]) -> Iterable[TrailerCheck]:
    """Returns each commit after K_TRAILER_SINCE below each given repository root, oldest first."""
    if not K_SINCE:
        return []
    return [
        _check_of(commit)
        for root in paths if root.is_dir()
        for commit in commits_since(root, K_SINCE)
    ]


def rule_trailer(check: TrailerCheck) -> Iterator[Issue]:
    """Yields an issue for each fault of the `Backlog:` line of a commit, placed on its short hash."""
    path = check.root / f"commit-{check.sha[:9]}"
    for problem in trailer_problems(check.message, check.known, check.id_pattern):
        yield Issue(path, 1, problem)


K_CHECKER = Checker(
    description="Check that each commit names the backlog entry it serves.",
    collect=collect,
    rules={"rule_trailer": rule_trailer},
)

if __name__ == "__main__":
    sys.exit(run(K_CHECKER))
