# test_commands.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the `map` commands a Sushi command line mounts."""

from __future__ import annotations

from pathlib import Path

import pytest
import typer
from typer.testing import CliRunner

from sushicore.map.commands import create_map_app, register_map_command

from .sample_repository import two_tier_sample


pytestmark = pytest.mark.medium


class _RecordingWindow:
    """Remembers the pages it was asked to show."""

    def __init__(self) -> None:
        """Starts with no pages."""
        self.pages: list[Path] = []

    def open(self, page: Path) -> None:
        """Records *page* and shows nothing."""
        self.pages.append(page)


class _FilesInMemory:
    """Answers the paths and the texts of one mapping, and touches no disk."""

    def __init__(self, texts: dict[str, str]) -> None:
        """Keeps *texts*, each file's text by its path."""
        self._texts = texts

    def paths(self) -> list[str]:
        """Returns the paths the mapping holds."""
        return sorted(self._texts)

    def read(self, path: str) -> str:
        """Returns the text the mapping holds for *path*."""
        return self._texts[path]


@pytest.fixture
def repository(tmp_path, monkeypatch) -> Path:
    """Writes the two-tier sample to a temporary folder."""
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    for relative, text in two_tier_sample().items():
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


def _run(root: Path, *arguments: str, window: _RecordingWindow | None = None):
    """Runs the map application on *root* and returns the exit code and the reported text."""
    lines: list[str] = []
    app = create_map_app(
        program="sx", project_root=lambda: root, report=lines.append, window=window or _RecordingWindow()
    )
    result = CliRunner().invoke(app, list(arguments))
    return result.exit_code, "\n".join(lines)


def test_map_alone_writes_the_page_and_opens_it(repository):
    """Writes build/map/index.html and hands that file to the window."""
    window = _RecordingWindow()
    code, _ = _run(repository, window=window)
    assert code == 0
    assert window.pages == [repository / "build" / "map" / "index.html"]
    assert window.pages[0].is_file()


def test_map_with_no_open_opens_nothing(repository):
    """Writes the page and leaves the screen alone."""
    window = _RecordingWindow()
    _run(repository, "--no-open", window=window)
    assert window.pages == []


def test_who_lists_the_users_of_a_module(repository):
    """Names every module that depends on core."""
    code, text = _run(repository, "who", "core")
    assert code == 0 and text.startswith("3 modules depend on core")


def test_the_commands_read_the_repository_through_the_files_they_are_given(tmp_path):
    """Answers from a source in memory while the root on disk is empty."""
    lines: list[str] = []
    app = create_map_app(
        program="sx", project_root=lambda: tmp_path, report=lines.append,
        files=lambda _root: _FilesInMemory(two_tier_sample()),
    )
    result = CliRunner().invoke(app, ["who", "core"])
    assert result.exit_code == 0 and lines[0].startswith("3 modules depend on core")


def test_deps_lists_what_a_module_needs(repository):
    """Names what the app module depends on."""
    code, text = _run(repository, "deps", "app")
    assert code == 0 and "scene" in text and "core" in text


def test_why_prints_the_line_that_creates_the_dependency(repository):
    """Points at the include that makes app need core."""
    code, text = _run(repository, "why", "app", "core")
    assert code == 0 and "app/main.cpp:2" in text


def test_why_says_so_when_there_is_no_dependency(repository):
    """Answers plainly for two modules that are not connected."""
    assert _run(repository, "why", "core", "app") == (0, "core does not depend on app")


def test_detach_counts_what_still_needs_a_module(repository):
    """Reports the modules, includes and files that hold scene in place."""
    code, text = _run(repository, "detach", "scene")
    assert code == 0 and "1 modules still need it, through 1 includes in 1 files" in text


def test_detach_says_so_when_nothing_holds_the_module(repository):
    """Reports a clean removal for a module nobody uses."""
    assert _run(repository, "detach", "audio") == (0, "nothing outside depends on audio; it comes out clean")


def test_problems_prints_each_section_with_its_count(repository):
    """Prints the findings with their counts, and the unused link itself."""
    code, text = _run(repository, "problems")
    assert code == 0
    assert "declared in CMake, but nothing includes it: 1" in text
    assert "audio -> core" in text


@pytest.mark.parametrize("arguments", [("who", "nope"), ("deps", "nope"), ("why", "nope", "core"), ("detach", "nope")])
def test_an_unknown_module_ends_the_command_with_status_one(repository, arguments):
    """Prints the name that was not found and exits with 1."""
    code, text = _run(repository, *arguments)
    assert code == 1 and "no module is called `nope`" in text


def test_register_mounts_the_group_under_map(repository):
    """Adds `map` to a command line, with its subcommands below it."""
    lines: list[str] = []
    app = typer.Typer()

    @app.command()
    def other() -> None:
        """Keeps the application a group of commands."""

    register_map_command(app, program="sx", panel="Code", project_root=lambda: repository, report=lines.append)
    result = CliRunner().invoke(app, ["map", "who", "scene"])
    assert result.exit_code == 0 and lines[0].startswith("1 modules depend on scene")


@pytest.mark.parametrize("name", ["who", "deps", "why", "detach", "problems"])
def test_every_subcommand_gives_an_example_that_starts_with_its_own_command(tmp_path: Path, name: str) -> None:
    """A mounting command line's help test reads the epilog as the command's example."""
    app = create_map_app(program="sx", project_root=lambda: tmp_path)
    command = typer.main.get_command(app).commands[name]

    assert command.epilog is not None
    assert command.epilog.startswith(f"sx map {name}")


def test_problems_with_check_ends_with_status_one_when_there_is_a_finding(repository):
    """Fails a check run on the sample's unused link."""
    code, text = _run(repository, "problems", "--check")
    assert code == 1 and "audio -> core" in text


def test_problems_with_check_ends_with_status_zero_when_nothing_is_found(tmp_path):
    """Passes a check run on a graph whose every link is used."""
    clean = two_tier_sample()
    clean["modules/audio/include/audio/clip.hpp"] = "#include <core/id.hpp>\n"
    app = create_map_app(
        program="sx", project_root=lambda: tmp_path, report=lambda _line: None,
        files=lambda _root: _FilesInMemory(clean),
    )
    assert CliRunner().invoke(app, ["problems", "--check"]).exit_code == 0
