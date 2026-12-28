# detach.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Declares `map detach`."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from ..map_session import MapSession
from ..relation_text import relation_line

if TYPE_CHECKING:
    import typer


@final
class DetachCommand:
    """Shows what still needs the modules that would leave."""

    def add_to(self, app: "typer.Typer", session: MapSession, say: str) -> None:
        """Declares `detach` on *app*."""
        import typer

        @app.command(
            help="Show what stands in the way of unplugging modules.",
            epilog=f"{say} detach physics water",
        )
        def detach(
            modules: list[str] = typer.Argument(..., help="The modules that would leave together."),
        ) -> None:
            """Lists every module outside *modules* that still depends on one of them."""
            analysis = session.analysis()
            known = analysis.repository.modules
            with session.failing():
                leaving = {analysis.find(name).directory for name in modules}
            relations = analysis.detachment(leaving)
            names = ", ".join(sorted(known[directory].name for directory in leaving))
            if not relations:
                session.report(f"nothing outside depends on {names}; it comes out clean")
                return
            holders = {relation.source for relation in relations}
            files = set().union(*(analysis.files_between(relation) for relation in relations))
            includes = sum(relation.includes for relation in relations)
            links = sum(1 for one in relations if one.link is not None and one.link.direct)
            session.report(
                f"to unplug {names}: {len(holders)} modules still need it, "
                f"through {includes} includes in {len(files)} files and {links} CMake dependencies"
            )
            for relation in relations:
                line = relation_line(relation, relation.source, analysis.repository)
                session.report(f"{line}  -> {known[relation.target].name}")
