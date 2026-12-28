# test_only_header.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the headers that only tests include."""

from __future__ import annotations

import posixpath
from collections import Counter
from collections.abc import Iterable
from typing import final

from ..evidence import Evidence
from ..finding import Finding, RuleCard, Severity
from ..model import Location

K_HEADER_SUFFIXES = frozenset({".h", ".hh", ".hpp", ".hxx"})


@final
class TestOnlyHeaderRule:
    """Reports, per module, the headers only its own tests or their own source file include."""

    card = RuleCard(
        name="test-only-header",
        severity=Severity.WASTE,
        title="Headers no shipped file includes",
        why="A test keeps the code alive while nothing that ships runs it.",
        remedy=(
            "Use the header, delete it with its source and test, or keep it when code outside "
            "this repository includes it."
        ),
    )

    def find(self, evidence: Evidence) -> Iterable[Finding]:
        """Yields one finding for each module that has such headers, the one with the most first."""
        owners = evidence.repository.owners
        named = Counter(posixpath.basename(path) for path in evidence.repository.files)
        used: set[str] = set()
        for include in evidence.repository.includes:
            if self._keeps(evidence, include.source, include.target):
                used.add(include.target)
        lonely: dict[str, list[str]] = {}
        for path in evidence.repository.files:
            owner = owners.get(path)
            if not owner or path in used or posixpath.splitext(path)[1] not in K_HEADER_SUFFIXES:
                continue
            if evidence.is_test_file(path) or named[posixpath.basename(path)] > 1:
                continue
            lonely.setdefault(owner, []).append(path)
        for owner, paths in lonely.items():
            if not evidence.users[owner]:
                continue
            word = "header" if len(paths) == 1 else "headers"
            message = f"{evidence.name(owner)}: {len(paths)} {word}"
            yield Finding(
                self.card, (owner,), message, tuple(Location(p, 1) for p in paths), len(paths)
            )

    def _keeps(self, evidence: Evidence, source: str, header: str) -> bool:
        """Returns whether shipped code or another module's test includes *header*."""
        if evidence.is_test_file(source):
            return not evidence.is_own_test(source, evidence.repository.owners.get(header, header))
        return not self._is_pair(source, header)

    def _is_pair(self, source: str, header: str) -> bool:
        """Returns whether a source file and a header carry the same name."""
        stems = (posixpath.splitext(posixpath.basename(path))[0] for path in (source, header))
        return len(set(stems)) == 1
