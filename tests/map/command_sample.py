# command_sample.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Runs one `map` command over a repository held in memory."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from typer.testing import CliRunner

from sushicore.map.commands import create_map_app

from .sample_repository import MemoryRepositoryFiles, two_tier_sample


class MemoryChangeHistory:
    """Serves fixed commits as the history of a repository."""

    def __init__(self, commits: Iterable[frozenset[str]] = ()) -> None:
        """Keeps *commits*, the files each one changed."""
        self._commits = list(commits)

    def commits(self) -> list[frozenset[str]]:
        """Returns the commits it was made with."""
        return self._commits


class RecordingWindow:
    """Remembers the pages it was asked to show."""

    def __init__(self) -> None:
        """Starts with no pages."""
        self.pages: list[Path] = []

    def open(self, page: Path) -> None:
        """Records *page* and shows nothing."""
        self.pages.append(page)


def run_map(
    *arguments: str,
    changed: dict[str, str] | None = None,
    root: Path = Path("sample"),
    window: RecordingWindow | None = None,
) -> tuple[int, str]:
    """Returns the exit code and the text of `map` over the two-tier sample with files *changed*."""
    lines: list[str] = []
    contents = {**two_tier_sample(), **(changed or {})}
    app = create_map_app(
        program="sx", project_root=lambda: root, report=lines.append,
        window=window or RecordingWindow(),
        files=lambda _root: MemoryRepositoryFiles(contents),
        history=lambda _root: MemoryChangeHistory(),
    )
    result = CliRunner().invoke(app, list(arguments))
    return result.exit_code, "\n".join(lines)
