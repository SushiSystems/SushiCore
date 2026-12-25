# follow_history.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads what each commit after a base presents to the page rule, in a few git calls for them all.

`docs_follow.read_follow` answers the same for one commit, or for the index, with a git call per
file. The tree of a commit is that of its parent with its raw changes put in, so only a parent the
range leaves out, the base or a merge, is listed.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from sushicore.tools.commits.history import K_RECORD, Commit, blob_texts, commits_since, git
from sushicore.tools.documentation import docs_follow
from sushicore.tools.documentation.docs_follow import Change, Follow, Versions

K_RAW_LOG = ("log", "--no-merges", "--reverse", "--raw", "-M", "--no-abbrev",
             f"--format={K_RECORD}%H")


@dataclass(frozen=True, slots=True)
class RawChange:
    """Holds one path a commit touches and its object on each side; an absent side is empty."""

    change: Change
    before: str
    after: str


def parse_raw(listing: str) -> dict[str, tuple[RawChange, ...]]:
    """Returns the changes of each commit, by its hash, from the output of K_RAW_LOG."""
    commits: dict[str, tuple[RawChange, ...]] = {}
    for record in listing.split(K_RECORD):
        sha, *lines = record.strip().splitlines() or [""]
        if sha:
            commits[sha] = tuple(_raw_change(line) for line in lines if line.startswith(":"))
    return commits


def _raw_change(line: str) -> RawChange:
    """Returns the change of one line, `:<mode> <mode> <object> <object> <status>` and its paths."""
    facts, *paths = line.split("\t")
    _, _, before, after, status = facts.split()
    change = Change("R", paths[1], paths[0]) if status[0] == "R" else Change(status[0], paths[0])
    return RawChange(change, before if before.strip("0") else "", after if after.strip("0") else "")


def tree_with(tree: Mapping[str, str], changes: Sequence[RawChange]) -> dict[str, str]:
    """Returns the object of each path of *tree* once *changes* are put in."""
    changed = dict(tree)
    for raw in changes:
        if raw.change.old_path or not raw.after:
            changed.pop(raw.change.old_path or raw.change.path, None)
        if raw.after:
            changed[raw.change.path] = raw.after
    return changed


def follows_since(root: Path, since: str) -> list[tuple[Commit, Follow]]:
    """Returns each non-merge commit after *since*, oldest first, with what it presents to the rules."""
    commits = commits_since(root, since)
    changes = parse_raw(git(root, *K_RAW_LOG, f"{since}..HEAD") or "")
    trees: dict[str, dict[str, str]] = {}
    for commit in commits:
        if commit.parent not in trees:
            trees[commit.parent] = docs_follow.listing_of(root, commit.parent)
        trees[commit.sha] = tree_with(trees[commit.parent], changes.get(commit.sha, ()))
    texts = blob_texts(root, sorted({blob for raws in changes.values() for raw in raws
                                     if raw.change.path.endswith(docs_follow.K_MARKDOWN)
                                     for blob in (raw.before, raw.after) if blob}))
    docs_follow.remember_pages(root, [trees[commit.sha] for commit in commits])
    return [(commit, _follow(commit, changes.get(commit.sha, ()), trees, texts))
            for commit in commits]


def _follow(commit: Commit, raws: Sequence[RawChange], trees: Mapping[str, Mapping[str, str]],
            texts: Mapping[str, str]) -> Follow:
    """Returns what *commit* presents, from the trees and the page texts already read."""
    after = trees[commit.sha]
    return Follow(
        changes=tuple(raw.change for raw in raws),
        message=commit.message,
        ignored=docs_follow.K_IGNORED,
        pages=docs_follow.pages_of(commit.root, after),
        versions=tuple(Versions(texts.get(raw.before, ""), texts.get(raw.after, ""))
                       for raw in raws if raw.change.path.endswith(docs_follow.K_MARKDOWN)),
        tree_before=frozenset(trees[commit.parent]),
        tree_after=frozenset(after),
    )
