# record_reminder.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Names the backlog entries and design topics that changed files touch and the change has not updated.

The hooks print what it returns, and nothing here refuses a change. An entry is touched through its
`Source` cell, a topic through the modules it names, and a work folder file through where it lies.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from pathlib import Path, PurePosixPath

from sushicore.backlog import BacklogError, BacklogStore, Entry, entries_on
from sushicore.backlog.model import source_path
from sushicore.backlog.store import K_CONFIG
from sushicore.design import DesignError, DesignStore, TopicResolver
from sushicore.errors import SushiCoreError
from sushicore.tools.documentation.design_status import is_new_work_folder

K_BACKLOG = "python -m sushicore.backlog"
K_DESIGN = "python -m sushicore.design"
K_DESIGN_FOLDER = "docs/design/"
K_WORK_ROOT = ("docs", "agent")
K_DESIGN_FILE = "SPEC.md"
K_PAGE_SUFFIX = ".md"


class RecordsError(SushiCoreError):
    """Reports a backlog or design folder that could not be read."""


def entry_reminders(entries: Iterable[Entry], changed: Sequence[str]) -> list[str]:
    """Returns a line for each open entry whose `Source` covers a changed path."""
    return [
        f"{entry.ident} {entry.title}: if this finishes it, {K_BACKLOG} close {entry.ident}"
        for entry in entries_on(entries, changed)
    ]


def topic_reminders(resolver: TopicResolver, changed: Sequence[str]) -> list[str]:
    """Returns a line for each topic owning a changed module file while its own pages did not change."""
    written = {resolver.topic_of(path) for path in changed if path.startswith(K_DESIGN_FOLDER)}
    owners = {
        resolver.topic_of(path) for path in changed
        if not path.startswith(K_DESIGN_FOLDER) and not path.endswith(K_PAGE_SUFFIX)
    }
    return [
        f"design {name}: write a decision made or a phase moved into it ({K_DESIGN} show {name})"
        for name in sorted(owners - written - {None})
    ]


def work_folder_reminders(changed: Sequence[str]) -> list[str]:
    """Returns a line for each file in a new work folder, and each spec no topic received."""
    designed = any(path.startswith(K_DESIGN_FOLDER) for path in changed)
    found = []
    for path in changed:
        parts = PurePosixPath(path).parts
        if parts[:2] != K_WORK_ROOT or len(parts) < 4:
            continue
        if is_new_work_folder(parts[2]):
            line = f"{path}: docs/agent/ takes no new folder; the design goes to its topic, the rest to the backlog"
        elif parts[-1] == K_DESIGN_FILE and not designed:
            line = f"{path}: write this design into its topic ({K_DESIGN} owner <path>, then page and phase)"
        else:
            continue
        found.append(line)
    return found


def read_reminders(root: Path, changed: Sequence[str]) -> list[str]:
    """Returns the reminders for changed paths of a repository, from its backlog and design folders.

    Raises:
        RecordsError: When a record file cannot be read.
    """
    if not changed:
        return []
    try:
        backlog = BacklogStore(root)
        entries = backlog.entries() if (backlog.folder / K_CONFIG).is_file() else []
        return [
            *entry_reminders(entries, changed),
            *topic_reminders(DesignStore(root).resolver(), changed),
            *work_folder_reminders(changed),
        ]
    except (BacklogError, DesignError, OSError, UnicodeDecodeError) as error:
        raise RecordsError(f"cannot read the records of {root.as_posix()}: {error}") from error


def reminder_lines(reminders: Sequence[str]) -> list[str]:
    """Returns the reminders indented under their heading; empty without reminders."""
    return [f"  {reminder}" for reminder in reminders]
