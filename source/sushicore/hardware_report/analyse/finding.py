# finding.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Defines what a rule finds in a fleet, and the interface every rule has."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import IntEnum
from typing import Protocol, final

from .fleet import Fleet


class Severity(IntEnum):
    """Orders findings: what is broken, what is slow, and what a reader should know."""

    BROKEN = 0
    SLOW = 1
    NOTE = 2


@final
@dataclass(frozen=True, slots=True)
class Finding:
    """Holds one thing a rule found; `weight` orders findings of one severity, the largest first."""

    severity: Severity
    rule: str
    device: str
    subject: str
    message: str
    weight: float = 0.0
    program: str = ""


class FindingRule(Protocol):
    """Looks for one kind of trouble."""

    def find(self, fleet: Fleet) -> Iterable[Finding]:
        """Yields every place in *fleet* where the trouble is."""
        ...
