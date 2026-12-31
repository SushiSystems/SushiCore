# editor.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Every change the backlog commands make: add, set, move, close, pin, and the areas.

Each change reads the store, refuses a result that would break a rule of the backlog, and
writes the files it touched and the index.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import final

from .errors import EntryNotFoundError, RefusedChangeError
from .model import (
    K_OWNER_PRIORITIES,
    K_REFERENCE,
    K_SIBLING,
    K_URGENT_PRIORITIES,
    K_URGENT_REASONS,
    Entry,
    normal_origin,
    split_references,
)
from .store import (
    K_CONFIG,
    K_IDS,
    K_PIN_CEILING,
    AreaFile,
    BacklogConfig,
    BacklogStore,
    is_area_name,
    render_detail,
    with_fact,
)


@final
@dataclass(frozen=True, slots=True)
class Closed:
    """What closing an entry did: the entry it deleted and the changelog line to write."""

    entry: Entry
    area: str
    changelog_line: str


@final
class BacklogEditor:
    """Makes the changes of the backlog commands on one store."""

    def __init__(self, store: BacklogStore, *, owner_allows: Callable[[Entry], bool]) -> None:
        """Keeps the store the changes are made on and who is asked about a P2 or P3 entry with no permission."""
        self.store = store
        self._owner_allows = owner_allows

    def add_work(
        self, *, area: str, priority: str, title: str, done_when: str, source: str = "",
        blocked_by: str = "", state: str | None = None, origin: str = "", because: str = "",
        approved: str = "",
    ) -> Entry:
        """Adds an entry and returns it with its new ID.

        Args:
            approved: The words the owner allowed a P2 or P3 entry with; they are kept in its detail file,
                and nobody is asked.

        @throws RefusedChangeError When a value breaks a rule, the area is unknown, a P0 or P1 entry
            names no reason, or a P2 or P3 entry has no permission.
        """
        _refuse_reason(priority, because)
        _refuse_approval(priority, approved)
        entry = self._add_row(
            area=area, priority=priority, title=title, done_when=done_when, source=source,
            blocked_by=blocked_by, state=state, origin=origin, approved=approved,
        )
        facts = _grounds(because, approved)
        if facts:
            self._write_detail(entry, facts)
        return entry

    def add_issue(
        self, *, area: str, priority: str, title: str, done_when: str, symptom: str,
        workaround: str, origin: str = "", source: str = "", blocked_by: str = "", because: str = "",
        approved: str = "",
    ) -> Entry:
        """Adds an entry for a condition a reader meets, with its symptom and workaround in its detail file.

        An entry whose origin is not the repository's own waits on the fix from where it comes
        from, so without a block given it is blocked by that origin. *approved* is as in `add_work`.

        @throws RefusedChangeError When a value breaks a rule, the area is unknown, a P0 or P1 entry
            names no reason, or a P2 or P3 entry has no permission.
        """
        _refuse_reason(priority, because)
        _refuse_approval(priority, approved)
        written = normal_origin(origin)
        entry = self._add_row(
            area=area, priority=priority, title=title, done_when=done_when, source=source,
            blocked_by=blocked_by or _origin_block(written), state=None, origin=written, approved=approved,
        )
        facts = [("Symptom", symptom), ("Workaround", workaround)]
        self._write_detail(entry, facts + _grounds(because, approved))
        return entry

    def set_value(
        self, ident: str, column: str, value: str, *, because: str = "", approved: str = "",
    ) -> Entry:
        """Changes one column of an entry and returns it.

        A state other than ``blocked`` also clears Blocked by, so an entry can leave a block in one change.

        @throws RefusedChangeError When the new value breaks a rule, an entry is raised to P0 or P1
            with no reason or lowered to P2 or P3 with no permission, or a reason or a permission is
            given with another column.
        """
        if (because or approved) and column != "Pri":
            raise RefusedChangeError("--because and --approved go with Pri")
        located = self.store.find(ident)
        changed = located.entry.with_value(column, self._cell(column, value))
        if column == "State" and value != "blocked":
            changed = changed.with_value("Blocked by", "")
        _refuse_problems(changed)
        raised = changed.priority != located.entry.priority
        if column == "Pri" and (raised or because):
            _refuse_reason(changed.priority, because)
        if column == "Pri":
            _refuse_approval(changed.priority, approved)
        if raised:
            self._require_owner(changed, approved)
        area = self.store.read_area(located.area)
        area.put(changed)
        self._save(area)
        for name, words in _grounds(because, approved):
            text = self.store.read_detail(changed.ident) or render_detail(changed.ident, changed.title, [])
            self.store.write_detail(changed.ident, with_fact(text, name, words))
        return changed

    def close(self, ident: str, *, commit: str | None = None) -> Closed:
        """Deletes an entry and its detail, records the ID as closed and returns its changelog line.

        The line names *commit* when there is one. A close made in the commit that does the work
        has no hash to name yet, and its line names the ID alone.

        @throws RefusedChangeError When another open entry cites the ID.
        """
        located = self.store.find(ident)
        entry = located.entry
        id_map = self.store.id_map()
        citing = [
            other.ident for other in self.store.entries()
            if entry.ident in {id_map.resolved(cited) for cited in other.cited()}
        ]
        if citing:
            raise RefusedChangeError(f"{entry.ident} is cited by {', '.join(citing)}; change those first")
        area = self.store.read_area(located.area)
        area.drop(entry.ident)
        ledger = self.store.ledger()
        ledger.close(entry.ident)
        self.store.write_ledger(ledger)
        self.store.files.remove(self.store.detail_path(entry.ident))
        config = self.store.config()
        if entry.ident in config.pins:
            self.store.write_config(
                BacklogConfig(config.areas, tuple(p for p in config.pins if p != entry.ident)))
        self._save(area)
        where = f"{entry.ident}, `{commit}`" if commit else entry.ident
        line = f"- {self.store.today().isoformat()} — {located.area.lower()}: {entry.title} ({where})."
        return Closed(entry, located.area, line)

    def pin(self, ident: str, position: int | None = None) -> tuple[str, ...]:
        """Puts an entry in the owner's pins, at a position or last, and returns the pins.

        @throws RefusedChangeError When the entry is a decision, or the pins are full.
        """
        entry = self.store.find(ident).entry
        if entry.state == "decision":
            raise RefusedChangeError(f"{entry.ident} is not work an agent can take")
        config = self.store.config()
        pins = [pin for pin in config.pins if pin != entry.ident]
        if len(pins) >= K_PIN_CEILING:
            raise RefusedChangeError(f"the pins are full at {K_PIN_CEILING}; unpin one first")
        pins.insert(len(pins) if position is None else max(position - 1, 0), entry.ident)
        return self._write_pins(config, tuple(pins))

    def unpin(self, ident: str) -> tuple[str, ...]:
        """Takes an ID out of the pins and returns the pins.

        @throws EntryNotFoundError When the ID is not pinned.
        """
        config = self.store.config()
        wanted = self.store.id_map().resolved(ident)
        if wanted not in config.pins:
            raise EntryNotFoundError(f"{ident} is not pinned")
        return self._write_pins(config, tuple(pin for pin in config.pins if pin != wanted))

    def add_area(self, area: str) -> tuple[str, ...]:
        """Adds an area to the configuration, writes its empty file and returns the areas.

        @throws RefusedChangeError When the name is not an area name or is taken.
        """
        if not is_area_name(area):
            raise RefusedChangeError(f"'{area}' is not an area name: upper case words joined by _")
        has_config = self.store.files.is_file(self.store.folder / K_CONFIG)
        config = self.store.config() if has_config else BacklogConfig(())
        if area in config.areas:
            raise RefusedChangeError(f"the area {area} exists")
        areas = tuple(sorted((*config.areas, area)))
        self.store.write_config(BacklogConfig(areas, config.pins))
        if not self.store.files.is_file(self.store.folder / K_IDS):
            self.store.write_ledger(self.store.ledger())
        self.store.write_area(self.store.read_area(area))
        self.store.write_index()
        return areas

    def move(self, ident: str, area: str) -> str:
        """Moves an entry to another area and returns the area it left.

        @throws RefusedChangeError When the area is unknown.
        """
        self._known_area(area)
        located = self.store.find(ident)
        source = self.store.read_area(located.area)
        source.drop(located.entry.ident)
        target = self.store.read_area(area)
        target.put(located.entry)
        self.store.write_area(source)
        self._save(target)
        return located.area

    def merge_areas(self, into: str, source: str) -> int:
        """Moves every entry of one area into another, deletes the emptied area, and returns the count.

        @throws RefusedChangeError When either area is unknown or they are the same.
        """
        self._known_area(into)
        self._known_area(source)
        if into == source:
            raise RefusedChangeError("an area is not merged into itself")
        moving = self.store.read_area(source)
        target = self.store.read_area(into)
        for entry in moving.entries():
            target.put(entry)
        self.store.write_area(target)
        self.store.files.remove(self.store.area_path(source))
        config = self.store.config()
        self.store.write_config(
            BacklogConfig(tuple(area for area in config.areas if area != source), config.pins))
        self.store.write_index()
        return len(moving.entries())

    def _known_area(self, area: str) -> None:
        """Raises when the area is not configured."""
        if area not in self.store.config().areas:
            raise RefusedChangeError(
                f"'{area}' is not an area; the areas are {', '.join(self.store.config().areas)}")

    def _add_row(
        self, *, area: str, priority: str, title: str, done_when: str, source: str, blocked_by: str,
        state: str | None, origin: str, approved: str,
    ) -> Entry:
        """Adds the row of a new entry, blocked when something blocks it, and returns it."""
        blocks = self._current_ids(blocked_by)
        chosen = state or ("blocked" if blocks else "open")
        return self._add(area, lambda ident: Entry(
            ident, priority, chosen, title, done_when, blocks, _source(source), normal_origin(origin),
            self.store.today(),
        ), approved)

    def _write_detail(self, entry: Entry, facts: list[tuple[str, str]]) -> None:
        """Writes the detail file of an entry."""
        self.store.write_detail(entry.ident, render_detail(entry.ident, entry.title, facts))

    def _add(self, area: str, build: Callable[[str], Entry], approved: str) -> Entry:
        """Takes the next ID, builds the entry, refuses it on a problem and writes it."""
        self._known_area(area)
        ledger = self.store.ledger()
        entry = build(ledger.take())
        _refuse_problems(entry)
        self._require_owner(entry, approved)
        parsed = self.store.read_area(area)
        parsed.put(entry)
        self.store.write_ledger(ledger)
        self._save(parsed)
        return entry

    def _require_owner(self, entry: Entry, approved: str) -> None:
        """Raises the proposal when the entry has an owner's priority and the owner has not allowed it."""
        if entry.priority in K_OWNER_PRIORITIES and not approved and not self._owner_allows(entry):
            raise RefusedChangeError(
                f"a {entry.priority} entry needs the owner's permission, and nothing was written. "
                f"Proposal: \"{entry.title}\", done when: {entry.done_when}. "
                "Finish it in the change, or ask the owner and run the command again with "
                "--approved \"<their words>\"")

    def _cell(self, column: str, value: str) -> str:
        """Returns the cell a given value is written as in its column."""
        if column == "Source":
            return _source(value)
        if column == "Origin":
            return normal_origin(value)
        if column == "Blocked by":
            return self._current_ids(value)
        return value

    def _current_ids(self, blocked_by: str) -> str:
        """Returns a Blocked by cell with each local ID from before `B-<n>` written as the ID it took."""
        id_map = self.store.id_map()
        items = []
        for item in split_references(blocked_by):
            match = K_REFERENCE.match(item)
            local = match is not None and match["owner"] is None
            items.append((id_map.resolve(item) or item) if local else item)
        return ", ".join(items)

    def _write_pins(self, config: BacklogConfig, pins: tuple[str, ...]) -> tuple[str, ...]:
        """Writes the pins and the index."""
        self.store.write_config(BacklogConfig(config.areas, pins))
        self.store.write_index()
        return pins

    def _save(self, area: AreaFile) -> None:
        """Writes an area file and the index."""
        self.store.write_area(area)
        self.store.write_index()


def _refuse_reason(priority: str, because: str) -> None:
    """Raises when a P0 or P1 entry names no reason, or a reason is none of the named ones."""
    if because not in K_URGENT_REASONS and (because or priority in K_URGENT_PRIORITIES):
        reasons = ", ".join(K_URGENT_REASONS)
        raise RefusedChangeError(f"{priority} says why with --because: {reasons}")


def _refuse_approval(priority: str, approved: str) -> None:
    """Raises when a permission is given for an entry that needs none, or runs over one line."""
    if approved and priority not in K_OWNER_PRIORITIES:
        raise RefusedChangeError(f"--approved goes with {' and '.join(K_OWNER_PRIORITIES)}; {priority} needs none")
    if len(approved.splitlines()) > 1:
        raise RefusedChangeError("--approved is one line")


def _grounds(because: str, approved: str) -> list[tuple[str, str]]:
    """Returns the facts of a detail file that say why an entry is urgent or who allowed it."""
    return [(name, words) for name, words in (("Because", because), ("Approved", approved)) if words]


def _origin_block(origin: str) -> str:
    """Returns what an entry of another origin waits on: the sibling's entry, or the fix from outside."""
    if not origin:
        return ""
    if K_SIBLING.match(origin):
        return origin
    return f"external: the fix from the {origin}"


def _refuse_problems(entry: Entry) -> None:
    """Raises when the entry breaks a rule of the backlog."""
    problems = entry.problems()
    if problems:
        raise RefusedChangeError(f"{entry.ident}: " + "; ".join(problems))


def _source(value: str) -> str:
    """Returns a Source cell: a bare path is put in backticks, the section mark kept."""
    text = value.strip()
    if not text or text.startswith("`"):
        return text
    path, mark, section = text.partition(" §")
    return f"`{path}`" + (f" §{section}" if mark else "")
