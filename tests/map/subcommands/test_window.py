# test_window.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests `map` alone, which draws the page; the page is written to a temporary folder."""

from __future__ import annotations

import pytest

from ..command_sample import RecordingWindow, run_map


@pytest.mark.medium
def test_map_alone_writes_the_page_and_opens_it(tmp_path):
    """Writes build/map/index.html and hands that file to the window."""
    window = RecordingWindow()
    code, _ = run_map(root=tmp_path, window=window)
    assert code == 0
    assert window.pages == [tmp_path / "build" / "map" / "index.html"]
    assert window.pages[0].is_file()


@pytest.mark.medium
def test_map_with_no_open_opens_nothing(tmp_path):
    """Writes the page where it is told and leaves the screen alone."""
    window = RecordingWindow()
    run_map("--no-open", "--out", str(tmp_path / "page.html"), window=window)
    assert window.pages == [] and (tmp_path / "page.html").is_file()


@pytest.mark.small
def test_map_with_a_command_draws_no_page():
    """Leaves the window shut when a question is asked."""
    window = RecordingWindow()
    assert run_map("who", "core", window=window)[0] == 0 and window.pages == []
