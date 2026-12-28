# finding.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Defines what a rule finds in a dependency map, and the interface every rule has."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum
from typing import Protocol, final

from .evidence import Evidence
from .model import Location


class Severity(Enum):
    """Says what a finding is; the first is the most urgent."""

    VIOLATION = "violation"  #: The code breaks the structure the repository declares.
    WASTE = "waste"  #: Something is kept that nothing needs.
    ADVICE = "advice"  #: The structure holds and could be better.


@final
@dataclass(frozen=True, slots=True)
class RuleCard:
    """Explains one rule: what it finds, why that matters and what to do about it.

    `is_gate` says that a finding is proven by the source lines alone, so the check command of a
    repository may fail on it.
    """

    name: str
    severity: Severity
    title: str
    why: str
    remedy: str
    is_gate: bool = False


@final
@dataclass(frozen=True, slots=True)
class Finding:
    """Holds one place a rule names.

    `modules` are module folders: the one to change first, then the other ones the finding ties it
    to. `where` are the lines that show it, and `weight` orders the findings of one rule. `files`
    are the files it is about when the modules alone do not tell it from another finding.
    """

    card: RuleCard
    modules: tuple[str, ...]
    message: str
    where: tuple[Location, ...] = ()
    weight: float = 0.0
    files: tuple[str, ...] = ()

    @property
    def names(self) -> tuple[str, ...]:
        """Returns what tells this finding from the others of its rule: its files or modules."""
        return self.files or self.modules


class FindingRule(Protocol):
    """Looks for one kind of trouble."""

    card: RuleCard

    def find(self, evidence: Evidence) -> Iterable[Finding]:
        """Yields every place in *evidence* where the trouble is."""
        ...
