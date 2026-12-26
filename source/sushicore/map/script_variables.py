# script_variables.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Holds the values a CMake script gives its variables, over every branch of a condition."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import final


@final
@dataclass(slots=True)
class _Condition:
    """Holds what the branches of one open `if` gave: the finished ones and the one being read."""

    finished: dict[str, list[str]] = field(default_factory=dict)
    current: dict[str, list[str]] = field(default_factory=dict)


@final
class ScriptVariables:
    """Holds each variable's values; the branches of one condition add up, since any may be taken."""

    def __init__(self) -> None:
        """Starts with no variable and no open condition."""
        self.values: dict[str, list[str]] = {}
        self._conditions: list[_Condition] = []

    def assign(self, name: str, values: list[str]) -> None:
        """Gives a variable its values, after those an earlier branch of the open condition gave."""
        earlier = self._conditions[-1].finished.get(name, []) if self._conditions else []
        self._store(name, [*earlier, *(value for value in values if value not in earlier)])

    def append(self, name: str, values: list[str]) -> None:
        """Adds values at the end of a variable."""
        self._store(name, [*self.values.get(name, []), *values])

    def open_condition(self) -> None:
        """Enters the first branch of an `if`."""
        self._conditions.append(_Condition())

    def next_branch(self) -> None:
        """Enters the next branch of the open condition."""
        if self._conditions:
            condition = self._conditions[-1]
            condition.finished.update(condition.current)
            condition.current = {}

    def close_condition(self) -> None:
        """Leaves the open condition, whose values count as given by the branch around it."""
        if self._conditions:
            self.next_branch()
            closed = self._conditions.pop()
            if self._conditions:
                self._conditions[-1].current.update(closed.finished)

    def _store(self, name: str, values: list[str]) -> None:
        """Keeps a variable's values and notes that the branch being read gave them."""
        self.values[name] = values
        if self._conditions:
            self._conditions[-1].current[name] = values
