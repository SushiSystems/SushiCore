# private_reach.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the includes of a header another module keeps to itself."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ..dependency_analysis import is_nested
from ..evidence import Evidence
from ..finding import Finding, RuleCard, Severity
from ..model import Location

K_PUBLIC_FOLDER = "include"
K_PRIVATE_FOLDERS = frozenset({"source", "src", "detail", "internal"})


@final
class PrivateReachRule:
    """Reports each module that includes from the source folder of another one.

    The other module has to publish an `include` folder, which is what makes the rest private. A
    module inside its folder and one that links its internal target may read it.
    """

    card = RuleCard(
        name="private-reach",
        severity=Severity.VIOLATION,
        title="Includes a header another module keeps private",
        why="The owner may change that header at any time, and the code outside breaks with it.",
        remedy=(
            "Include a public header instead, or ask the owning module to publish what "
            "is needed."
        ),
        is_gate=True,
    )

    def find(self, evidence: Evidence) -> Iterable[Finding]:
        """Yields one finding for each pair of modules, with every include that reaches in."""
        owners = evidence.repository.owners
        publishing = {
            owner for path, owner in owners.items()
            if path[len(owner) + 1:].startswith(f"{K_PUBLIC_FOLDER}/")
        }
        reached: dict[tuple[str, str], list[Location]] = {}
        for include in evidence.repository.includes:
            source, target = owners.get(include.source), owners.get(include.target)
            if not source or not target or source == target or evidence.is_test_file(
                include.source
            ):
                continue
            if target not in publishing or is_nested(source, target):
                continue
            if (source, target) in evidence.repository.opened:
                continue
            if evidence.analysis.ships(target) and self._is_private(include.target, target):
                reached.setdefault((source, target), []).append(
                    Location(include.source, include.line)
                )
        for (source, target), lines in reached.items():
            word = "include" if len(lines) == 1 else "includes"
            message = f"{evidence.name(source)} -> {evidence.name(target)}, {len(lines)} {word}"
            yield Finding(self.card, (source, target), message, tuple(lines), len(lines))

    def _is_private(self, path: str, module: str) -> bool:
        """Returns whether *path* lies in a private folder, outside the include folder."""
        folders = path[len(module) + 1:].split("/")[:-1]
        return bool(folders) and folders[0] in K_PRIVATE_FOLDERS
