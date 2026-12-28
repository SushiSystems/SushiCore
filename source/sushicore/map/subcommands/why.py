# why.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Declares `map why`."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from ..map_session import MapSession
from ..relation_text import line_of

if TYPE_CHECKING:
    import typer


@final
class WhyCommand:
    """Shows the chain that makes one module need another."""

    def add_to(self, app: "typer.Typer", session: MapSession, say: str) -> None:
        """Declares `why` on *app*."""
        import typer

        @app.command(
            help="Show the chain that makes one module need another.",
            epilog=f"{say} why editor core",
        )
        def why(
            module: str = typer.Argument(..., help="The module that depends."),
            needs: str = typer.Argument(..., help="The module it ends up needing."),
        ) -> None:
            """Prints a shortest chain from *module* to *needs*, with the lines that make it."""
            analysis = session.analysis()
            with session.failing():
                start, goal = analysis.find(module), analysis.find(needs)
            chain = analysis.path(start.directory, goal.directory)
            if not chain:
                session.report(f"{start.name} does not depend on {goal.name}")
                return
            steps = f"{len(chain)} step{'s' if len(chain) > 1 else ''}"
            session.report(f"{start.name} needs {goal.name} through {steps}")
            modules = analysis.repository.modules
            for relation in chain:
                names = f"{modules[relation.source].name} -> {modules[relation.target].name}"
                session.report(f"  {names:<48} {line_of(relation) or ''}")
