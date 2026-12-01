# command_context.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""What every `backlog` command shares: the repository, the printing, the unverified entries and the history."""

from __future__ import annotations

import datetime
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any, final

from .history import Recorded
from .model import Entry
from .order import age, is_late
from .store import BacklogStore, Located

K_NO_STAMP = "no verification stamp exists; run tools/check_all.py to write one"
K_UNVERIFIED = " unverified"


def json_option() -> Any:
    """Returns the `--json` option of a command that can print its result as JSON."""
    import typer

    return typer.Option(False, "--json", help="Print JSON, for an agent.")


def shown_path(path: Path, root: Path) -> str:
    """Returns a path from the root when it is under it."""
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def entry_payload(item: Located, today: datetime.date) -> dict:
    """Returns an entry as a JSON object: its columns, its area, its age and whether it is late."""
    entry = item.entry
    payload: dict = dict(zip(entry.COLUMNS, entry.cells()))
    payload["Area"] = item.area
    payload["Age"] = age(entry, today)
    payload["Late"] = is_late(entry, today)
    return payload


def entry_line(entry: Entry, today: datetime.date) -> str:
    """Returns one entry as a line of text."""
    late = " late" if is_late(entry, today) else ""
    return f"{entry.ident} {entry.priority} {entry.state}{late} {age(entry, today)}d: {entry.title}"


def is_unverified(entry: Entry, ids: frozenset[str]) -> bool:
    """Returns whether an open entry is named after the verification stamp."""
    return entry.state == "open" and entry.ident in ids


@final
class CommandContext:
    """The repository, the printing, the stamp and the history a command reads, held once for the group."""

    def __init__(
        self,
        *,
        invocation: str,
        project_root: Callable[[], Path],
        report: Callable[[str], None],
        unverified: Callable[[Path], frozenset[str] | None],
        history: Callable[[Path], Recorded | None],
    ) -> None:
        """Keeps what an example starts with, the root, the printer, the stamp and history readers.

        *invocation* is the command line that runs the group, such as `sx backlog` or
        `python -m sushicore.backlog`, so each example runs as printed.
        """
        self.invocation = invocation
        self.project_root = project_root
        self.report = report
        self._unverified = unverified
        self._history = history

    def history(self) -> Recorded | None:
        """Returns what git recorded of the backlog, or None when git cannot read it."""
        return self._history(self.project_root())

    def store(self) -> BacklogStore:
        """Returns the store of the repository the CLI runs in."""
        return BacklogStore(self.project_root())

    def emit(self, payload: object, lines: list[str], as_json: bool) -> None:
        """Prints the result as JSON or as lines."""
        if as_json:
            self.report(json.dumps(payload, indent=2))
        else:
            for line in lines:
                self.report(line)

    def emit_entries(self, chosen: list[Located], empty: str, as_json: bool) -> None:
        """Prints entries with the unverified mark, and the no-stamp line when there is no stamp.

        An ID from before `B-<n>` that a commit names marks the entry it became.
        """
        current = self.store()
        today = current.today()
        marked = self._unverified(self.project_root())
        id_map = current.id_map()
        ids = frozenset(id_map.resolved(ident) for ident in marked or ())
        payload = [{**entry_payload(item, today), "Unverified": is_unverified(item.entry, ids)} for item in chosen]
        lines = [entry_line(item.entry, today) + (K_UNVERIFIED if is_unverified(item.entry, ids) else "")
                 for item in chosen] or ([empty] if empty else [])
        if marked is None:
            lines.append(K_NO_STAMP)
        self.emit(payload, lines, as_json)
