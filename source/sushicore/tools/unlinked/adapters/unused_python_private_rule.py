# unused_python_private_rule.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reports module-private Python definitions that no file of the repository uses."""

from __future__ import annotations

from collections.abc import Iterator
from typing import final

from sushicore.tools.unlinked.adapters.python_private_collector import python_privates_of
from sushicore.tools.unlinked.model import Finding, RepoIndex


@final
class UnusedPythonPrivateRule:
    """Reports a private definition its module never uses, no other file names and no protocol declares."""

    @property
    def name(self) -> str:
        """Names the rule."""
        return "rule_unused_python_private"

    def findings(self, index: RepoIndex) -> Iterator[Finding]:
        """Yields one finding per such definition."""
        privates = python_privates_of(index)
        for candidate in privates.definitions:
            if candidate.name in privates.protocol_names:
                continue
            owner = index.seen_in.get(candidate.name)
            if owner is None or owner == candidate.file_id:
                yield Finding(candidate.path, candidate.line,
                              f"unused private symbol: {candidate.name} is never referenced")
