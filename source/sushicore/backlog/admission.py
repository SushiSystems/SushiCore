# admission.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Matches backlog entries to paths through their `Source` cells."""

from __future__ import annotations

from collections.abc import Iterable

from .model import Entry, source_path

K_DOCS_PREFIX = "docs/"


def covers(source: str, path: str) -> bool:
    """Returns whether a `Source` cell names *path* or a folder that holds it."""
    named = source_path(source)
    if not named:
        return False
    folder = named.rstrip("/")
    return path == folder or path.startswith(folder + "/")


def entries_on(entries: Iterable[Entry], paths: Iterable[str]) -> list[Entry]:
    """Returns each entry whose `Source` covers one of *paths*, in the order given."""
    wanted = list(paths)
    return [entry for entry in entries if any(covers(entry.source, path) for path in wanted)]
