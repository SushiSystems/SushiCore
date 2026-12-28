# test_map_session.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what the commands of the map share."""

from __future__ import annotations

from pathlib import Path

import pytest
import typer

from sushicore.map.errors import MapError
from sushicore.map.map_session import MapSession

from .command_sample import MemoryChangeHistory, RecordingWindow
from .sample_repository import MemoryRepositoryFiles, two_tier_sample


pytestmark = pytest.mark.small


def _session(lines: list[str]) -> MapSession:
    """Returns a session over the two-tier sample whose one commit changed core."""
    return MapSession(
        lambda: Path("sample"), lines.append, RecordingWindow(),
        lambda _root: MemoryRepositoryFiles(two_tier_sample()),
        lambda _root: MemoryChangeHistory([frozenset({"modules/core/README.md"})]),
    )


def test_evidence_joins_the_repository_with_its_history():
    """Names the repository after its folder and counts the commit on core."""
    evidence = _session([]).evidence()
    assert evidence.repository.name == "sample" and evidence.changes == {"modules/core": 1}


def test_failing_turns_an_error_of_the_map_into_a_line_and_status_one():
    """Prints the message instead of a traceback."""
    lines: list[str] = []
    with pytest.raises(typer.Exit) as raised, _session(lines).failing():
        raise MapError("no such thing")
    assert raised.value.exit_code == 1 and lines == ["no such thing"]


def test_failing_lets_any_other_error_through():
    """Leaves a defect of the program visible as itself."""
    with pytest.raises(ZeroDivisionError), _session([]).failing():
        raise ZeroDivisionError
