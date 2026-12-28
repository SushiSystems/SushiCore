# who.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Declares `map who`."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from ..map_session import MapSession
from ..relation_text import relation_line

if TYPE_CHECKING:
    import typer


@final
class WhoCommand:
    """Lists the modules that depend on one."""

    def add_to(self, app: "typer.Typer", session: MapSession, say: str) -> None:
        """Declares `who` on *app*."""
        import typer

        @app.command(help="List who depends on a module.", epilog=f"{say} who core")
        def who(module: str = typer.Argument(..., help="A module name or its folder.")) -> None:
            """Lists the modules that depend on *module*, the heaviest user first."""
            analysis = session.analysis()
            with session.failing():
                found = analysis.find(module)
            relations = analysis.dependents(found.directory)
            session.report(
                f"{len(relations)} modules depend on {found.name}  ({found.directory})"
            )
            for relation in relations:
                session.report(relation_line(relation, relation.source, analysis.repository))
