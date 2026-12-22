# model.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The backlog entry, its columns and values, and one table row read or written.

The rules are in `docs/reference/BACKLOG.md`.
"""

from __future__ import annotations

import datetime
import re
from dataclasses import dataclass, replace
from typing import ClassVar, final

from .errors import RowError

K_PREFIX = "B"
K_PRIORITIES = ("P0", "P1", "P2", "P3")
K_URGENT_PRIORITIES = ("P0", "P1")
#: The priorities an entry takes only with the owner's permission.
K_OWNER_PRIORITIES = ("P2", "P3")
#: What makes an entry P0 or P1; `add` takes one of these for it.
K_URGENT_REASONS = ("data-loss", "broken-gate", "regression", "security", "no-workaround", "blocks-work")
K_STATES = ("decision", "open", "blocked", "unmeasured")
K_ORIGINS = ("toolchain", "dependency")
K_OWN = "own"
K_TITLE_CEILING = 90
K_DONE_WHEN_CEILING = 160
K_ID = re.compile(r"^B-(?P<number>[1-9]\d*)$")
K_LEGACY_ID = re.compile(r"^(?P<prefix>RW|KI)-(?P<number>[1-9]\d*)$")
K_REFERENCE = re.compile(r"^(?:(?P<owner>[a-z0-9][a-z0-9_.-]*) )?(?P<id>(?:B|RW|KI)-[1-9]\d*)$")
K_SIBLING = re.compile(r"^(?P<owner>[a-z0-9][a-z0-9_.-]*) (?P<id>(?:B|RW|KI)-[1-9]\d*)$")
K_EXTERNAL = re.compile(r"^external: \S")
K_SOURCE = re.compile(r"^`(?P<path>[^`]+)`(?: §\d+(?:\.\d+)*)?$")
K_ESCAPED_PIPE = "\\|"
K_SPLIT = re.compile(r"(?<!\\)\|")


def split_row(line: str) -> list[str]:
    """Returns the cells of a table row, unescaped and trimmed.

    @throws RowError When the line is not a table row.
    """
    text = line.strip()
    if not (text.startswith("|") and text.endswith("|")) or len(text) < 2:
        raise RowError(f"not a table row: {line!r}")
    return [cell.strip().replace(K_ESCAPED_PIPE, "|") for cell in K_SPLIT.split(text[1:-1])]


def join_row(cells: list[str]) -> str:
    """Returns the table row that holds *cells*, with each pipe inside a cell escaped."""
    escaped = [cell.replace("|", K_ESCAPED_PIPE) for cell in cells]
    return "| " + " | ".join(escaped) + " |"


def split_references(value: str) -> list[str]:
    """Returns the items of a list cell such as `Blocked by`, separated by commas."""
    if K_EXTERNAL.match(value):
        return [value]
    return [item.strip() for item in value.split(",") if item.strip()]


def id_number(ident: str) -> int:
    """Returns the number of an ID such as B-12.

    @throws RowError When the text is not an ID of the form B-<n>.
    """
    match = K_ID.match(ident)
    if match is None:
        raise RowError(f"'{ident}' is not an ID of the form B-<n>")
    return int(match["number"])


def source_path(source: str) -> str | None:
    """Returns the path a `Source` cell names, or None when the cell is empty or out of shape."""
    match = K_SOURCE.match(source)
    return None if match is None else match["path"]


def normal_origin(origin: str) -> str:
    """Returns the Origin cell a given origin is written as: `own` is the empty cell."""
    text = origin.strip()
    return "" if text == K_OWN else text


@final
@dataclass(frozen=True, slots=True)
class Entry:
    """One backlog entry: the work, when it is done, where it comes from and its place in the order."""

    COLUMNS: ClassVar[tuple[str, ...]] = (
        "ID", "Pri", "State", "Title", "Done when", "Blocked by", "Source", "Origin", "Opened",
    )
    EDITABLE: ClassVar[dict[str, str]] = {
        "Pri": "priority", "State": "state", "Title": "title", "Done when": "done_when",
        "Blocked by": "blocked_by", "Source": "source", "Origin": "origin",
    }

    ident: str
    priority: str
    state: str
    title: str
    done_when: str
    blocked_by: str
    source: str
    origin: str
    opened: datetime.date

    @classmethod
    def from_cells(cls, cells: list[str]) -> Entry:
        """Returns the entry a row holds.

        @throws RowError When the row has the wrong number of cells or an unreadable date.
        """
        if len(cells) != len(cls.COLUMNS):
            raise RowError(
                f"a row has {len(cls.COLUMNS)} cells, {', '.join(cls.COLUMNS)}; found {len(cells)}")
        return cls(*cells[:-1], _date(cells[-1]))

    def cells(self) -> list[str]:
        """Returns the row's cells in column order."""
        return [
            self.ident, self.priority, self.state, self.title, self.done_when, self.blocked_by,
            self.source, self.origin, self.opened.isoformat(),
        ]

    def with_value(self, column: str, value: str) -> Entry:
        """Returns a copy with one editable column changed.

        @throws RowError When the column is not one a caller may set.
        """
        if column not in self.EDITABLE:
            raise RowError(f"'{column}' cannot be set; the columns are {', '.join(self.EDITABLE)}")
        return replace(self, **{self.EDITABLE[column]: value})

    def is_own(self) -> bool:
        """Returns whether the repository itself is where the entry comes from."""
        return not self.origin

    def blocks(self) -> list[str]:
        """Returns the IDs this entry waits on, without external reasons."""
        return [item for item in split_references(self.blocked_by) if K_REFERENCE.match(item)]

    def cited(self) -> list[str]:
        """Returns each entry ID this entry cites: its blocks and the sibling's entry it comes from."""
        return self.blocks() + ([self.origin] if K_SIBLING.match(self.origin) else [])

    def problems(self) -> list[str]:
        """Returns each value of the entry that breaks a rule of the backlog."""
        found: list[str] = []
        if K_ID.match(self.ident) is None:
            found.append("ID is B-<n>")
        if self.source and source_path(self.source) is None:
            found.append("Source is one path in backticks, then an optional '§<n>'")
        if self.priority not in K_PRIORITIES:
            found.append(f"Pri is one of {', '.join(K_PRIORITIES)}")
        if self.state not in K_STATES:
            found.append(f"State is one of {', '.join(K_STATES)}")
        found += _length("Title", self.title, K_TITLE_CEILING)
        found += _length("Done when", self.done_when, K_DONE_WHEN_CEILING)
        if (self.state == "blocked") != bool(self.blocked_by):
            found.append("Blocked by is filled when State is blocked, and only then")
        for item in split_references(self.blocked_by):
            if not (K_REFERENCE.match(item) or K_EXTERNAL.match(item)):
                found.append(f"Blocked by: '{item}' is not an ID or 'external: <reason>'")
        if self.origin and self.origin not in K_ORIGINS and not K_SIBLING.match(self.origin):
            found.append("Origin is empty for own, or toolchain, dependency or '<repository> B-<n>'")
        return found


def _date(text: str) -> datetime.date:
    """Returns the ISO date a cell holds."""
    try:
        return datetime.date.fromisoformat(text)
    except ValueError as error:
        raise RowError(f"Opened is an ISO date; found '{text}'") from error


def _length(column: str, value: str, ceiling: int) -> list[str]:
    """Returns a problem when a cell is empty or longer than its ceiling."""
    if not value:
        return [f"{column} is required"]
    if len(value) > ceiling:
        return [f"{column} is {len(value)} characters; the ceiling is {ceiling}"]
    return []
