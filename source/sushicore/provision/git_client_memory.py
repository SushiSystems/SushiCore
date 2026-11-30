# git_client_memory.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""A git client that clones from a table of known tags and commits and runs no git."""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Collection, Mapping, final

from .git_client import IGitClient
from .head_reading import HeadReading
from .head_state import HeadState


@final
class InMemoryGitClient(IGitClient):
    """Clones the tags it was told about, leaves HEAD at the tag's commit and records each clone.

    It writes nothing; a test that needs a checkout on disk hands in *materialize*.

    Args:
        tags: The commit each ``(url, tag)`` points at.
        commit: The commit every tag outside the table points at; ``None`` makes them fail.
        clones: Whether clones and commit checkouts succeed at all.
        checkout_head: The HEAD every commit checkout lands at; the requested commit when ``None``,
            so a test sets it to make a checkout end off its pin.
        untrusted: The checkouts git refuses because another user owns them.
    """

    def __init__(self, tags: Mapping[tuple[str, str], str] | None = None, *,
                 commit: str | None = None, clones: bool = True,
                 heads: Mapping[Path, str] | None = None, default_head: str = "",
                 materialize: Callable[[Path], None] | None = None,
                 checkout_head: str | None = None,
                 untrusted: Collection[Path] = ()) -> None:
        """Hold the tag table, the fallback commit, the clone switch and the fixed HEADs."""
        self._checkout_head = checkout_head
        self._materialize = materialize
        self._tags = dict(tags or {})
        self._commit = commit
        self._clones = clones
        self._heads = {path.resolve(): head for path, head in (heads or {}).items()}
        self._default_head = default_head
        self._untrusted = {path.resolve() for path in untrusted}
        self.calls: list[tuple[str, str, Path, bool]] = []
        self.checkouts: list[tuple[str, str, Path, bool, bool]] = []

    def clone_tag(self, url: str, tag: str, destination: Path, dry_run: bool) -> bool:
        """Record the clone; unless *dry_run*, set the HEAD of *destination* and materialize it."""
        self.calls.append((url, tag, destination, dry_run))
        landed = self._tags.get((url, tag), self._commit)
        if not self._clones or landed is None:
            return False
        if dry_run:
            return True
        self._heads[destination.resolve()] = landed
        if self._materialize is not None:
            self._materialize(destination)
        return True

    def checkout_commit(self, url: str, commit: str, destination: Path, dry_run: bool, *,
                        shallow: bool = True) -> bool:
        """Record the checkout; unless *dry_run*, set the HEAD of *destination* and materialize it."""
        self.checkouts.append((url, commit, destination, dry_run, shallow))
        if not self._clones:
            return False
        if dry_run:
            return True
        self._heads[destination.resolve()] = commit if self._checkout_head is None else self._checkout_head
        if self._materialize is not None:
            self._materialize(destination)
        return True

    def read_head(self, checkout: Path) -> HeadReading:
        """Return the lower-case HEAD of *checkout*, a refusal when untrusted, else unreadable."""
        if checkout.resolve() in self._untrusted:
            return HeadReading(HeadState.UNTRUSTED, message="fatal: detected dubious ownership")
        commit = self._heads.get(checkout.resolve(), self._default_head).lower()
        if not commit:
            return HeadReading(HeadState.UNREADABLE, message="fatal: not a git repository")
        return HeadReading(HeadState.READ, commit=commit)
