# map_command.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Defines the interface of one command of the `map` group."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from .map_session import MapSession

if TYPE_CHECKING:
    import typer


class MapCommand(Protocol):
    """Answers one question about a repository from the command line."""

    def add_to(self, app: "typer.Typer", session: MapSession, say: str) -> None:
        """Declares the command on *app*; *say* is how the line that starts the group reads."""
        ...
