# deps.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Declares `map deps`."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from ..map_session import MapSession
from ..relation_text import relation_line

if TYPE_CHECKING:
    import typer


@final
class DepsCommand:
    """Lists what one module depends on."""

    def add_to(self, app: "typer.Typer", session: MapSession, say: str) -> None:
        """Declares `deps` on *app*."""
        import typer

        @app.command(help="List what a module depends on.", epilog=f"{say} deps core")
        def deps(module: str = typer.Argument(..., help="A module name or its folder.")) -> None:
            """Lists the modules *module* depends on, the most included first."""
            analysis = session.analysis()
            with session.failing():
                found = analysis.find(module)
            relations = analysis.dependencies(found.directory)
            session.report(
                f"{found.name} depends on {len(relations)} modules  ({found.directory})"
            )
            for relation in relations:
                session.report(relation_line(relation, relation.target, analysis.repository))
