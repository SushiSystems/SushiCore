# migrate.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Moves a backlog of remaining work and known issues to one table of `B-<n>` and writes `ID_MAP.md`.

An `RW-<n>` keeps its number as `B-<n>`; each `KI-<n>` takes the next free number, and its
symptom, workaround and fix move into the entry's detail file.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass
from typing import final

from .errors import BacklogError, RefusedChangeError, RowError
from .model import (
    K_LEGACY_ID,
    K_REFERENCE,
    K_SIBLING,
    Entry,
    normal_origin,
    split_references,
    split_row,
)
from .store import (
    K_IDS,
    K_LEGACY_SECTIONS,
    K_LEGACY_TABLES,
    AreaFile,
    BacklogConfig,
    BacklogStore,
    IdLedger,
    IdMap,
    parse_ranges,
    render_detail,
)

K_WORK_SECTION, K_ISSUE_SECTION = K_LEGACY_SECTIONS
K_WORK_TABLE, K_ISSUE_TABLE = K_LEGACY_TABLES
K_WORK_COLUMNS = ("ID", "Pri", "State", "Title", "Done when", "Blocked by", "Source", "Opened")
K_ISSUE_COLUMNS = ("ID", "Origin", "Symptom", "Workaround", "Fix", "Source", "Opened")
K_NO_WORKAROUND = "none"
K_WITH_WORKAROUND = "P2"
K_WITHOUT_WORKAROUND = "P1"
K_CHOSEN_PRIORITY = "P3"
K_GONE = "the symptom is gone"
K_CHOSEN = "a limitation chosen on purpose; the detail file gives the reason"

Row = dict[str, str]


@final
@dataclass(frozen=True, slots=True)
class MigrateResult:
    """What `migrate` changed: each old ID with the ID it took."""

    renames: tuple[tuple[str, str], ...]


@final
@dataclass(slots=True)
class _LegacyArea:
    """The rows of one area file of before `B-<n>`: its work and its known issues."""

    area: str
    work: list[Row]
    issues: list[Row]


@final
class BacklogMigrator:
    """Rewrites a store of RW and KI tables as one table of `B-<n>` per area."""

    def __init__(self, store: BacklogStore) -> None:
        """Keeps the store the migration rewrites."""
        self.store = store

    def run(self) -> MigrateResult:
        """Moves every entry to its `B-<n>` and writes the areas, the counter, the map, the pins, the details and the index.

        @throws RefusedChangeError When the store holds `B-<n>` already.
        @throws BacklogError When a file of the store cannot be read.
        """
        counters = self.store.read_toml(self.store.folder / K_IDS)
        if not any(name in counters for name in K_LEGACY_TABLES):
            raise RefusedChangeError("the backlog holds one table of B-<n> already; nothing to migrate")
        config = self.store.config()
        legacy = [self._read(area) for area in config.areas]
        ledger = _ledger(counters, legacy)
        id_map = IdMap(_renames(legacy, ledger))
        open_ids = frozenset(id_map.renames.values())
        for area in legacy:
            moved = AreaFile(area.area)
            for row in area.work:
                entry = _work_entry(row, id_map)
                moved.put(entry)
                self._move_detail(row["ID"], entry, [])
            for row in area.issues:
                entry = _issue_entry(row, id_map, open_ids)
                moved.put(entry)
                self._move_detail(row["ID"], entry, _issue_facts(row))
            self.store.write_area(moved)
        self.store.write_ledger(ledger)
        self.store.write_id_map(id_map)
        self.store.write_config(
            BacklogConfig(config.areas, tuple(id_map.resolved(pin) for pin in config.pins)))
        self.store.write_index()
        return MigrateResult(tuple(id_map.renames.items()))

    def _read(self, area: str) -> _LegacyArea:
        """Returns the rows of an area file of before `B-<n>`; an area with no file is empty.

        @throws BacklogError When a line is not in the shape the tool wrote.
        """
        path = self.store.area_path(area)
        found = _LegacyArea(area, [], [])
        if not self.store.files.is_file(path):
            return found
        table: list[Row] | None = None
        header: list[str] = []
        for number, line in enumerate(self.store.files.read_text(path).splitlines(), start=1):
            if line in (K_WORK_SECTION, K_ISSUE_SECTION):
                table = found.work if line == K_WORK_SECTION else found.issues
                header = []
                continue
            if table is None or not line.startswith("|"):
                continue
            try:
                cells = split_row(line)
            except RowError as error:
                raise BacklogError(f"{path}:{number}: {error}") from error
            if not header:
                header = cells
                if tuple(header) not in (K_WORK_COLUMNS, K_ISSUE_COLUMNS):
                    raise BacklogError(f"{path}:{number}: the columns are not those of RW or KI")
                continue
            if all(set(cell) <= {"-", ":"} and cell for cell in cells):
                continue
            if len(cells) != len(header):
                raise BacklogError(f"{path}:{number}: a row has {len(header)} cells; found {len(cells)}")
            table.append(dict(zip(header, cells)))
        return found

    def _move_detail(self, old: str, entry: Entry, facts: list[tuple[str, str]]) -> None:
        """Moves the detail file of an old ID to the new one, adding *facts*, or writes one for the facts alone."""
        source = self.store.detail_path(old)
        if self.store.files.is_file(source):
            text = _renamed_heading(self.store.files.read_text(source), old, entry.ident)
            if facts:
                text = text.rstrip("\n") + "\n\n" + "\n".join(f"- {name}: {value}" for name, value in facts) + "\n"
            self.store.files.remove(source)
            self.store.write_detail(entry.ident, text)
        elif facts:
            self.store.write_detail(entry.ident, render_detail(entry.ident, entry.title, facts))


def _ledger(counters: dict, legacy: list[_LegacyArea]) -> IdLedger:
    """Returns the one counter: past every RW number ever taken, with the closed RW numbers."""
    work = counters.get(K_WORK_TABLE, {})
    highest = max((_number(row["ID"]) for area in legacy for row in area.work), default=0)
    return IdLedger(
        max(int(work.get("next", 1)), highest + 1), parse_ranges(str(work.get("closed", ""))))


def _renames(legacy: list[_LegacyArea], ledger: IdLedger) -> dict[str, str]:
    """Returns each open RW with its own number and each open KI with the next free one, KI in number order."""
    renames = {row["ID"]: f"B-{_number(row['ID'])}" for area in legacy for row in area.work}
    issues = sorted((row["ID"] for area in legacy for row in area.issues), key=_number)
    for ident in issues:
        renames[ident] = ledger.take()
    return renames


def _work_entry(row: Row, id_map: IdMap) -> Entry:
    """Returns a row of remaining work as an entry of its own origin, its local blocks renamed."""
    return Entry(
        id_map.resolved(row["ID"]), row["Pri"], row["State"], row["Title"], row["Done when"],
        _renamed_blocks(row["Blocked by"], id_map), row["Source"], "", _date(row["Opened"]),
    )


def _issue_entry(row: Row, id_map: IdMap, open_ids: frozenset[str]) -> Entry:
    """Returns a known issue as an entry: its symptom the title, blocked on its fix or its origin."""
    origin = normal_origin(row["Origin"])
    priority = K_WITH_WORKAROUND if row["Workaround"] != K_NO_WORKAROUND else K_WITHOUT_WORKAROUND
    state, blocked_by, done_when = "open", "", K_GONE
    fix = id_map.resolve(row["Fix"]) if K_LEGACY_ID.match(row["Fix"]) else None
    if origin and K_SIBLING.match(origin):
        state, blocked_by, done_when = "blocked", origin, f"the fix of {origin} is taken"
    elif origin:
        state, blocked_by = "blocked", f"external: the fix from the {origin}"
        done_when = f"the fix from the {origin} is taken"
    elif fix in open_ids:
        state, blocked_by, done_when = "blocked", fix, f"{fix} is closed and {K_GONE}"
    elif row["Fix"].startswith("none"):
        priority, done_when = K_CHOSEN_PRIORITY, K_CHOSEN
    return Entry(
        id_map.resolved(row["ID"]), priority, state, row["Symptom"], done_when, blocked_by,
        row["Source"], origin, _date(row["Opened"]),
    )


def _issue_facts(row: Row) -> list[tuple[str, str]]:
    """Returns the cells of a known issue that have no column in one table."""
    facts = [("Symptom", row["Symptom"]), ("Workaround", row["Workaround"])]
    return facts + ([("Fix", row["Fix"])] if row["Fix"] else [])


def _renamed_blocks(blocked_by: str, id_map: IdMap) -> str:
    """Returns a Blocked by cell with each local ID written as the ID it took."""
    items = []
    for item in split_references(blocked_by):
        match = K_REFERENCE.match(item)
        items.append(id_map.resolved(item) if match is not None and match["owner"] is None else item)
    return ", ".join(items)


def _renamed_heading(text: str, old: str, new: str) -> str:
    """Returns a detail file whose first line names the new ID in place of the old one."""
    first, newline, rest = text.partition("\n")
    if first.startswith(f"# {old}"):
        first = f"# {new}" + first[len(f"# {old}"):]
    return first + newline + rest


def _number(ident: str) -> int:
    """Returns the number of an ID of before `B-<n>`.

    @throws BacklogError When the text is not such an ID.
    """
    match = K_LEGACY_ID.match(ident)
    if match is None:
        raise BacklogError(f"'{ident}' is not an ID of the form RW-<n> or KI-<n>")
    return int(match["number"])


def _date(text: str) -> datetime.date:
    """Returns the ISO date an Opened cell holds.

    @throws BacklogError When the cell is not an ISO date.
    """
    try:
        return datetime.date.fromisoformat(text)
    except ValueError as error:
        raise BacklogError(f"Opened is an ISO date; found '{text}'") from error
