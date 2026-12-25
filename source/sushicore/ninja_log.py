# ninja_log.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads the records of a build tree's `.ninja_log`, and those one build added to it.

Ninja appends a record per output an edge wrote. A run that finds more than three records per output
first rewrites the file with the last one of each, so the file can be shorter after a build than
before it, and a position in it says nothing.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import final

#: The name of the log inside a build tree.
K_NINJA_LOG = ".ninja_log"


@final
@dataclass(frozen=True, slots=True)
class NinjaLogMark:
    """Holds the records a log had at one moment; an empty mark stands for a tree never built."""

    records: frozenset[str] = frozenset()


def _read_records(build_dir: Path) -> list[str]:
    """Returns the records of the log of *build_dir* in the order of the file, none without one."""
    log = build_dir / K_NINJA_LOG
    if not log.is_file():
        return []
    return [line for line in log.read_text(encoding="utf-8", errors="replace").splitlines()
            if line and not line.startswith("#")]


def mark_ninja_log(build_dir: Path) -> NinjaLogMark:
    """Returns a mark of what the log of *build_dir* holds now."""
    return NinjaLogMark(frozenset(_read_records(build_dir)))


def records_since(build_dir: Path, mark: NinjaLogMark) -> list[str]:
    """Returns the records the log of *build_dir* has gained since *mark*, in the file's order."""
    return [record for record in _read_records(build_dir) if record not in mark.records]
