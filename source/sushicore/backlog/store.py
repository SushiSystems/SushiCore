# store.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads and writes the backlog of one repository: `docs/backlog/` and the files in it.

The layout is in `docs/reference/BACKLOG.md`: one Markdown file per area holding one table,
`ids.toml` for the counter, `backlog.toml` for the areas and the pins, a generated `README.md`,
`ID_MAP.md` for the IDs from before `B-<n>`, and `detail/<ID>.md` for a longer explanation.
"""

from __future__ import annotations

import datetime
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterator, final

from ..files import DiskFiles, Files
from .errors import BacklogError, EntryNotFoundError, RowError
from .model import (
    K_ID,
    K_LEGACY_ID,
    K_PREFIX,
    K_PRIORITIES,
    K_STATES,
    Entry,
    id_number,
    join_row,
    split_row,
)

K_FOLDER = Path("docs") / "backlog"
K_INDEX = "README.md"
K_IDS = "ids.toml"
K_CONFIG = "backlog.toml"
K_ID_MAP = "ID_MAP.md"
K_DETAIL = "detail"
K_LEGACY_SECTIONS = ("## Remaining work", "## Known issues")
K_LEGACY_TABLES = ("work", "issue")
K_MIGRATE = "run `backlog migrate` to move it to one table of B-<n>"
K_AREA_NAME = re.compile(r"^[A-Z][A-Z0-9_]*$")
K_CONFLICT_MARK = re.compile(r"^(<{7}|={7}|>{7}|\|{7})(\s.*)?$")
K_PIN_CEILING = 10
K_MAP_COLUMNS = ("Old", "New")


@final
@dataclass(frozen=True, slots=True)
class Fault:
    """A line of a backlog file that is not in the shape the tool writes."""

    path: Path
    line: int
    message: str


@final
@dataclass(frozen=True, slots=True)
class Located:
    """An entry with the file and the line it was read from."""

    entry: Entry
    path: Path
    line: int
    area: str


@final
@dataclass(slots=True)
class AreaFile:
    """The entries of one area, in the order the file holds them."""

    area: str
    rows: list[Entry] = field(default_factory=list)
    lines: dict[str, int] = field(default_factory=dict)

    def entries(self) -> list[Entry]:
        """Returns the entries in the order of the table."""
        return list(self.rows)

    def put(self, entry: Entry) -> None:
        """Adds an entry, or replaces the one with its ID, and keeps the table sorted by ID."""
        kept = [item for item in self.rows if item.ident != entry.ident]
        kept.append(entry)
        kept.sort(key=lambda item: id_number(item.ident))
        self.rows[:] = kept

    def drop(self, ident: str) -> bool:
        """Removes the entry with the ID; returns whether there was one."""
        before = len(self.rows)
        self.rows[:] = [item for item in self.rows if item.ident != ident]
        return len(self.rows) != before


@final
@dataclass(frozen=True, slots=True)
class BacklogConfig:
    """The areas a repository allows and the owner's pins, from `backlog.toml`."""

    areas: tuple[str, ...]
    pins: tuple[str, ...] = ()


@final
@dataclass(slots=True)
class IdLedger:
    """The next number and every number ever closed, from `ids.toml`."""

    next: int = 1
    closed: set[int] = field(default_factory=set)

    def take(self) -> str:
        """Returns the next ID and moves the counter on."""
        number = self.next
        self.next = number + 1
        return f"{K_PREFIX}-{number}"

    def close(self, ident: str) -> None:
        """Records an ID as closed, so it is never used again."""
        self.closed.add(id_number(ident))

    def is_closed(self, ident: str) -> bool:
        """Returns whether the ID was closed."""
        return id_number(ident) in self.closed


@final
@dataclass(frozen=True, slots=True)
class IdMap:
    """Each ID from before `B-<n>` and the ID it took, from `ID_MAP.md`."""

    renames: dict[str, str] = field(default_factory=dict)

    def resolve(self, ident: str) -> str | None:
        """Returns the `B-<n>` an ID names now, or None when it names none.

        A `B-<n>` names itself. An `RW-<n>` kept its number unless the map says otherwise. A
        `KI-<n>` names an entry only through the map, since a closed issue took no number.
        """
        if K_ID.match(ident):
            return ident
        if ident in self.renames:
            return self.renames[ident]
        legacy = K_LEGACY_ID.match(ident)
        if legacy is not None and legacy["prefix"] == "RW":
            return f"{K_PREFIX}-{legacy['number']}"
        return None

    def resolved(self, ident: str) -> str:
        """Returns the `B-<n>` an ID names now, or the ID as given when it names none."""
        return self.resolve(ident) or ident

    def render(self) -> str:
        """Returns the text of `ID_MAP.md`, the only shape the tool writes."""
        lines = [
            "# ID map",
            "",
            "Written once by `backlog migrate`: each ID from before the move to one table, and the "
            "ID it took. Git history and old changelog lines keep the old ID as written.",
            "",
        ]
        rows = [[old, new] for old, new in sorted(self.renames.items(), key=_legacy_order)]
        return "\n".join(lines + _table(K_MAP_COLUMNS, rows)) + "\n"


def parse_id_map(text: str) -> IdMap:
    """Returns the map `ID_MAP.md` holds; a line that is not a row of an old ID and a new one is passed over."""
    renames: dict[str, str] = {}
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        try:
            cells = split_row(line)
        except RowError:
            continue
        if len(cells) == 2 and K_LEGACY_ID.match(cells[0]) and K_ID.match(cells[1]):
            renames[cells[0]] = cells[1]
    return IdMap(renames)


def conflict_lines(text: str) -> list[int]:
    """Returns the numbers of the lines of a file that are merge conflict markers."""
    return [
        number for number, line in enumerate(text.splitlines(), start=1)
        if K_CONFLICT_MARK.match(line)
    ]


def area_title(area: str) -> str:
    """Returns the heading of an area file: `CLI_TOOLS` becomes `Cli tools`."""
    return area.replace("_", " ").capitalize()


def render_area(area: AreaFile) -> str:
    """Returns the text of an area file, the only shape the tool writes."""
    lines = [f"# {area_title(area.area)}", ""]
    lines += _table(Entry.COLUMNS, [entry.cells() for entry in area.rows])
    return "\n".join(lines) + "\n"


def parse_area(
    path: Path, text: str, *, tolerate_conflicts: bool = False,
) -> tuple[AreaFile, list[Fault]]:
    """Returns the entries an area file holds and every line out of the shape the tool writes.

    With *tolerate_conflicts*, the marker lines a merge conflict leaves are dropped and the rows
    of both sides are kept, which is how `renumber` reads a file git could not merge.
    """
    area = AreaFile(path.stem)
    faults: list[Fault] = []
    header_seen = False
    for number, line in enumerate(text.splitlines(), start=1):
        if tolerate_conflicts and K_CONFLICT_MARK.match(line):
            continue
        if number == 1:
            if line != f"# {area_title(area.area)}":
                faults.append(Fault(path, 1, f"the title is '# {area_title(area.area)}'"))
            continue
        if line in K_LEGACY_SECTIONS:
            faults.append(Fault(path, number, f"the file holds the tables of RW and KI; {K_MIGRATE}"))
            continue
        if not line.strip():
            continue
        if not line.startswith("|"):
            faults.append(Fault(path, number, "an area file holds its title and one table"))
            continue
        try:
            cells = split_row(line)
        except RowError as error:
            faults.append(Fault(path, number, str(error)))
            continue
        if not header_seen:
            header_seen = True
            if tuple(cells) != Entry.COLUMNS:
                faults.append(Fault(path, number, f"the columns are {', '.join(Entry.COLUMNS)}"))
            continue
        if all(set(cell) <= {"-", ":"} and cell for cell in cells):
            continue
        try:
            entry = Entry.from_cells(cells)
        except RowError as error:
            faults.append(Fault(path, number, str(error)))
            continue
        area.rows.append(entry)
        area.lines[entry.ident] = number
    return area, faults


@final
class BacklogStore:
    """The backlog of one repository, read from and written to `docs/backlog/`."""

    def __init__(
        self,
        root: Path,
        today: Callable[[], datetime.date] = datetime.date.today,
        files: Files | None = None,
    ) -> None:
        """Keeps the repository root, the clock that dates a new entry and the files the store is in."""
        self.root = root
        self.folder = root / K_FOLDER
        self.today = today
        self.files: Files = files if files is not None else DiskFiles()

    def exists(self) -> bool:
        """Returns whether the repository has a backlog folder."""
        return self.files.is_dir(self.folder)

    def read_toml(self, path: Path) -> dict:
        """Returns a TOML file of the store, or an empty table when it is absent.

        @throws BacklogError When the file is not valid TOML.
        """
        if not self.files.is_file(path):
            return {}
        try:
            return tomllib.loads(self.files.read_text(path))
        except tomllib.TOMLDecodeError as error:
            raise BacklogError(f"{path}: {error}") from error

    def config(self) -> BacklogConfig:
        """Returns the areas and the pins.

        @throws BacklogError When `backlog.toml` is missing or names no area.
        """
        table = self.read_toml(self.folder / K_CONFIG).get("backlog", {})
        areas = tuple(table.get("areas", ()))
        if not areas:
            raise BacklogError(f"{self.folder / K_CONFIG} names no area under [backlog] areas")
        return BacklogConfig(areas, tuple(table.get("pins", ())))

    def write_config(self, config: BacklogConfig) -> None:
        """Writes `backlog.toml`."""
        text = (
            "[backlog]\n"
            f"areas = {_toml_list(config.areas)}\n"
            f"pins = {_toml_list(config.pins)}\n"
        )
        self._write(self.folder / K_CONFIG, text)

    def ledger(self) -> IdLedger:
        """Returns the counter and the closed IDs.

        @throws BacklogError When `ids.toml` is not valid, or still holds the counters of RW and KI.
        """
        data = self.read_toml(self.folder / K_IDS)
        if any(name in data for name in K_LEGACY_TABLES):
            raise BacklogError(f"{self.folder / K_IDS} holds the counters of RW and KI; {K_MIGRATE}")
        return IdLedger(int(data.get("next", 1)), parse_ranges(str(data.get("closed", ""))))

    def write_ledger(self, ledger: IdLedger) -> None:
        """Writes `ids.toml`, one line per value, so two branches conflict on one line."""
        text = f"next = {ledger.next}\nclosed = \"{format_ranges(ledger.closed)}\"\n"
        self._write(self.folder / K_IDS, text)

    def id_map(self) -> IdMap:
        """Returns the IDs from before `B-<n>` and the IDs they took; empty when there is no map."""
        path = self.folder / K_ID_MAP
        return parse_id_map(self.files.read_text(path)) if self.files.is_file(path) else IdMap()

    def write_id_map(self, id_map: IdMap) -> None:
        """Writes `ID_MAP.md` and the index, which links it."""
        self._write(self.folder / K_ID_MAP, id_map.render())
        self.write_index()

    def area_path(self, area: str) -> Path:
        """Returns the file of an area."""
        return self.folder / f"{area}.md"

    def read_area(self, area: str) -> AreaFile:
        """Returns the entries of an area; an area with no file yet is empty.

        @throws BacklogError When the file is not in the shape the tool writes.
        """
        path = self.area_path(area)
        if not self.files.is_file(path):
            return AreaFile(area)
        parsed, faults = parse_area(path, self.files.read_text(path))
        if faults:
            first = faults[0]
            raise BacklogError(f"{first.path}:{first.line}: {first.message}; run `backlog check`")
        return parsed

    def write_area(self, area: AreaFile) -> None:
        """Writes an area file."""
        self._write(self.area_path(area.area), render_area(area))

    def located(self) -> Iterator[Located]:
        """Yields every entry of every configured area, with where it was read."""
        for area in self.config().areas:
            parsed = self.read_area(area)
            for entry in parsed.entries():
                yield Located(entry, self.area_path(area), parsed.lines.get(entry.ident, 1), area)

    def entries(self) -> list[Entry]:
        """Returns every entry of every configured area."""
        return [item.entry for item in self.located()]

    def find(self, ident: str) -> Located:
        """Returns the entry with the ID, an ID from before `B-<n>` read through `ID_MAP.md`.

        @throws EntryNotFoundError When no open entry has it.
        """
        wanted = self.id_map().resolved(ident)
        for item in self.located():
            if item.entry.ident == wanted:
                return item
        raise EntryNotFoundError(f"{ident} names no open entry")

    def detail_path(self, ident: str) -> Path:
        """Returns the file that holds the longer explanation of an entry."""
        return self.folder / K_DETAIL / f"{ident}.md"

    def read_detail(self, ident: str) -> str:
        """Returns the text of an entry's detail file, or an empty string when it has none."""
        path = self.detail_path(ident)
        return self.files.read_text(path) if self.files.is_file(path) else ""

    def write_detail(self, ident: str, text: str) -> Path:
        """Writes the detail file of an entry and returns its path."""
        path = self.detail_path(ident)
        self._write(path, text)
        return path

    def relative(self, path: Path) -> str:
        """Returns a path from the repository root, as a Source cell writes it."""
        return path.relative_to(self.root).as_posix()

    def write_index(self) -> None:
        """Writes the generated `README.md`."""
        self._write(self.folder / K_INDEX, self.render_index())

    def render_index(self) -> str:
        """Returns the text of the generated `README.md`: each area, counted by state and priority."""
        config = self.config()
        lines = [
            "# Backlog",
            "",
            "Generated by the `backlog` commands; every change goes through them. "
            "`backlog next` gives the order, `backlog list --late` the entries past their age limit.",
            "",
            "| Area | Entries | " + " | ".join(K_STATES) + " | " + " | ".join(K_PRIORITIES) + " |",
            "| --- | --- | " + " | ".join("---" for _ in (*K_STATES, *K_PRIORITIES)) + " |",
        ]
        for area in config.areas:
            parsed = self.read_area(area)
            states = [str(sum(1 for item in parsed.rows if item.state == state)) for state in K_STATES]
            priorities = [
                str(sum(1 for item in parsed.rows if item.priority == priority))
                for priority in K_PRIORITIES
            ]
            lines.append(
                f"| [{area_title(area)}]({area}.md) | {len(parsed.rows)} | "
                + " | ".join(states) + " | " + " | ".join(priorities) + " |"
            )
        if config.pins:
            lines += ["", "Pinned by the owner: " + ", ".join(config.pins) + "."]
        if self.files.is_file(self.folder / K_ID_MAP):
            lines += ["", f"An ID from before `B-<n>` is found in the [ID map]({K_ID_MAP})."]
        return "\n".join(lines) + "\n"

    def _write(self, path: Path, text: str) -> None:
        """Writes a file of the store with LF line ends."""
        self.files.write_text(path, text)


def parse_ranges(text: str) -> set[int]:
    """Returns the numbers a list such as `1-4,7` names.

    @throws BacklogError When an item is not a number or a range.
    """
    found: set[int] = set()
    for item in (part.strip() for part in text.split(",")):
        if not item:
            continue
        low, _, high = item.partition("-")
        try:
            found.update(range(int(low), int(high or low) + 1))
        except ValueError as error:
            raise BacklogError(f"ids.toml: '{item}' is not a number or a range") from error
    return found


def format_ranges(numbers: set[int]) -> str:
    """Returns the shortest list of numbers and ranges, such as `1-4,7`."""
    parts: list[str] = []
    ordered = sorted(numbers)
    index = 0
    while index < len(ordered):
        start = index
        while index + 1 < len(ordered) and ordered[index + 1] == ordered[index] + 1:
            index += 1
        low, high = ordered[start], ordered[index]
        parts.append(str(low) if low == high else f"{low}-{high}")
        index += 1
    return ",".join(parts)


def render_detail(ident: str, title: str, facts: list[tuple[str, str]]) -> str:
    """Returns a detail file that opens with its ID and title and lists each fact as `- Name: value`."""
    lines = [f"# {ident} {title}", ""] + [f"- {name}: {value}" for name, value in facts]
    return "\n".join(lines) + "\n"


def with_fact(detail: str, name: str, value: str) -> str:
    """Returns *detail* with the line of the fact *name* holding *value*, in place of an earlier one."""
    kept = [line for line in detail.splitlines() if not line.startswith(f"- {name}:")]
    return "\n".join([*kept, f"- {name}: {value}"]) + "\n"


def is_area_name(name: str) -> bool:
    """Returns whether a name can be an area: upper case words joined by underscores."""
    return bool(K_AREA_NAME.match(name))


def _table(columns: tuple[str, ...], rows: list[list[str]]) -> list[str]:
    """Returns the lines of a table: the header, the rule and one line per row."""
    return [join_row(list(columns)), join_row(["---"] * len(columns)), *(join_row(row) for row in rows)]


def _legacy_order(item: tuple[str, str]) -> tuple[str, int]:
    """Returns the sort key of an old ID: its prefix, then its number."""
    match = K_LEGACY_ID.match(item[0])
    return (match["prefix"], int(match["number"])) if match else (item[0], 0)


def _toml_list(items: tuple[str, ...]) -> str:
    """Returns a TOML array of strings."""
    return "[" + ", ".join(f"\"{item}\"" for item in items) + "]"
