# test_app_window.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which program a map is opened with."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.map.app_window import AppWindow


pytestmark = pytest.mark.medium


def _opened(tmp_path: Path, **machine) -> tuple[list, list]:
    """Opens a page on a described machine; returns what was spawned and what fell back."""
    spawned: list = []
    fallen: list = []
    window = AppWindow(spawn=spawned.append, fallback=fallen.append, **machine)
    window.open(tmp_path / "index.html")
    return spawned, fallen


def test_open_uses_the_app_mode_of_an_installed_chromium(tmp_path):
    """Starts Chrome with --app, which gives the map a window of its own."""
    spawned, fallen = _opened(
        tmp_path, platform="win32", environment={"ProgramFiles": "P"}, exists=lambda path: True
    )
    assert spawned[0][1] == "--app=" + (tmp_path / "index.html").resolve().as_uri()
    assert fallen == []


def test_open_falls_back_to_the_default_browser_when_none_is_installed(tmp_path):
    """Hands the file address to the default browser."""
    spawned, fallen = _opened(
        tmp_path, platform="win32", environment={"ProgramFiles": "P"}, exists=lambda path: False
    )
    assert spawned == []
    assert fallen == [(tmp_path / "index.html").resolve().as_uri()]


def test_open_searches_the_path_on_linux(tmp_path):
    """Finds Chromium through the PATH lookup on Linux."""
    spawned, _ = _opened(
        tmp_path, platform="linux", which=lambda name: "/bin/chromium" if name == "chromium" else None,
        exists=lambda path: True,
    )
    assert spawned[0][0] == "/bin/chromium"


def test_open_looks_in_applications_on_a_mac(tmp_path):
    """Finds Chrome in /Applications on macOS."""
    spawned, _ = _opened(tmp_path, platform="darwin", exists=lambda path: "Chrome.app" in path)
    assert spawned[0][0].endswith("Google Chrome")
