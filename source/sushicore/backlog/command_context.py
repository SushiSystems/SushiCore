# command_context.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""What every `backlog` command shares: the repository, the printing and the history."""

from __future__ import annotations

import datetime
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any, final

from .editor import BacklogEditor
from .history import Recorded
from .model import Entry, source_path
from .order import age, is_late
from .store import BacklogStore, Located

TopicOf = Callable[[str], "str | None"]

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


def entry_payload(item: Located, today: datetime.date, design: str | None = None) -> dict:
    """Returns an entry as a JSON object: its columns, area, design topic, age and whether it is late."""
    entry = item.entry
    payload: dict = dict(zip(entry.COLUMNS, entry.cells()))
    payload["Area"] = item.area
    payload["Design"] = design
    payload["Age"] = age(entry, today)
    payload["Late"] = is_late(entry, today)
    return payload


def entry_line(entry: Entry, today: datetime.date, design: str | None = None) -> str:
    """Returns one entry as a line of text, its design topic in brackets when it has one."""
    late = " late" if is_late(entry, today) else ""
    topic = f" [{design}]" if design else ""
    return f"{entry.ident} {entry.priority} {entry.state}{late} {age(entry, today)}d{topic}: {entry.title}"


@final
class CommandContext:
    """The repository, the printing and the history a command reads, held once for the group."""

    def __init__(
        self,
        *,
        invocation: str,
        project_root: Callable[[], Path],
        report: Callable[[str], None],
        history: Callable[[Path], Recorded | None],
        topics: Callable[[Path], TopicOf],
        owner_allows: Callable[[Entry, Path], bool],
    ) -> None:
        """Keeps what an example starts with, the root, the printer and the history reader.

        *invocation* is the command line that runs the group, such as `sx backlog` or
        `python -m sushicore.backlog`, so each example runs as printed. *topics* returns, for a
        root, what tells the design topic a path belongs to. *owner_allows* asks the owner about a
        P2 or P3 entry of a root.
        """
        self.invocation = invocation
        self.project_root = project_root
        self.report = report
        self._history = history
        self._topics = topics
        self._owner_allows = owner_allows

    def editor(self) -> BacklogEditor:
        """Returns the editor of the repository's store, which asks the owner about P2 and P3."""
        store = self.store()
        return BacklogEditor(store, owner_allows=lambda entry: self._owner_allows(entry, store.root))

    def history(self) -> Recorded | None:
        """Returns what git recorded of the backlog, or None when git cannot read it."""
        return self._history(self.project_root())

    def store(self) -> BacklogStore:
        """Returns the store of the repository the CLI runs in."""
        return BacklogStore(self.project_root())

    def designs(self) -> Callable[[Entry], str | None]:
        """Returns what tells the design topic an entry belongs to, read from its Source once per call."""
        topic_of = self._topics(self.project_root())

        def design(entry: Entry) -> str | None:
            """Returns the topic of the entry's Source, or None when it has none."""
            path = source_path(entry.source)
            return None if path is None else topic_of(path)

        return design

    def emit(self, payload: object, lines: list[str], as_json: bool) -> None:
        """Prints the result as JSON or as lines."""
        if as_json:
            self.report(json.dumps(payload, indent=2))
        else:
            for line in lines:
                self.report(line)

    def emit_entries(self, chosen: list[Located], empty: str, as_json: bool) -> None:
        """Prints entries, or *empty* when there are none and it is not empty itself."""
        today = self.store().today()
        design = self.designs()
        topics = [design(item.entry) for item in chosen]
        payload = [entry_payload(item, today, topic) for item, topic in zip(chosen, topics)]
        lines = [entry_line(item.entry, today, topic) for item, topic in zip(chosen, topics)]
        lines = lines or ([empty] if empty else [])
        self.emit(payload, lines, as_json)
