# test_toolchain_chooser.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what ``<cli> toolchain`` lists, writes and warns about."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pytest

from sushicore.command_surface.toolchain_service import ToolchainRequest
from sushicore.console_memory import RecordingConsole
from sushicore.provision.toolchains.registry import ToolchainRegistry
from sushicore.toolchain_chooser import ToolchainChooser

from tests.provision.toolchains.invented_toolchain import invented_row, memory_search

pytestmark = pytest.mark.small

K_REGISTRY = ToolchainRegistry((invented_row("first", program="/first"), invented_row("second")))


@dataclass
class _Settings:
    """The settings the chooser reads."""

    toolchain: str = "first"
    cxx: str = ""

    def toolchain_search(self, root: Path):
        """Return a search that finds nothing; the invented toolchains do not ask it."""
        return memory_search()


class _Rig:
    """A module whose local settings are a dictionary."""

    def __init__(self, *, outranked_by: str = "", **settings: str) -> None:
        """Start with *settings*; an environment variable names *outranked_by* when it is set."""
        self.console = RecordingConsole()
        self.settings = dict(settings)
        self.written: list[Path] = []
        self._outranked_by = outranked_by
        self.chooser = ToolchainChooser(
            program="sx", console=self.console, load_config=self._load,
            find_root=lambda: Path("/repo"), config_dir=lambda root: root / "cli",
            registry=K_REGISTRY, write=self._write)

    def _load(self) -> _Settings:
        """Return the settings with every layer applied."""
        layers = {**self.settings, **({"toolchain": self._outranked_by} if self._outranked_by else {})}
        return _Settings(**layers)

    def _write(self, path: Path, values: dict, _header: list[str]) -> Path:
        """Merge *values* into the settings and record the file."""
        self.written.append(path)
        self.settings.update(values)
        return path

    def ask(self, name: str | None = None) -> int:
        """Run the command."""
        return self.chooser.toolchain(ToolchainRequest(name))

    def warnings(self) -> str:
        """Return every warning as one text."""
        return "\n".join(self.console.texts("warn"))


def test_the_list_marks_the_chosen_one_and_says_how_to_install_the_others():
    """Check the rows of the table."""
    rig = _Rig()
    assert rig.ask() == 0
    rows = next(call.args for call in rig.console.calls if call.kind == "table")[1]
    assert [row[:3] for row in rows] == [["yes", "first", "installed"],
                                         ["", "second", "not installed"]]
    assert [row[4] for row in rows] == ["", "sx setup --toolchain second"]
    assert (rig.written, rig.warnings()) == ([], "")


def test_a_choice_is_written_to_the_local_settings():
    """Check the file and the value, and that a missing toolchain is said at once."""
    rig = _Rig()
    assert rig.ask(" Second ") == 0
    assert rig.settings["toolchain"] == "second"
    assert rig.written == [Path("/repo/cli/config.local.toml")]
    assert "sx setup --toolchain second" in rig.warnings()


def test_an_unknown_name_writes_nothing():
    """Check that a typing error is refused with the known names."""
    rig = _Rig()
    assert rig.ask("dpcpp") == 1
    assert rig.written == []
    assert "second" in rig.console.texts("error")[0]


def test_an_unknown_name_in_the_settings_is_reported_by_the_list():
    """Check that the list still prints, and that the command fails."""
    rig = _Rig(toolchain="dpcpp")
    assert rig.ask() == 1
    assert "dpcpp" in rig.console.texts("error")[0]


def test_what_outranks_the_choice_is_said():
    """Check the warning of an environment variable and the one of a pinned compiler."""
    rig = _Rig(outranked_by="first", cxx="/pinned/c++")
    assert rig.ask("second") == 0
    assert "still chooses first" in rig.warnings()
    assert "/pinned/c++" in rig.warnings()
