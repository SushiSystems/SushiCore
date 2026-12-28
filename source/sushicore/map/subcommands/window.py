# window.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Declares what `map` does when no command is named: the window."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, final

from ..map_page import MapPage
from ..map_session import MapSession
from ..problem_finder import K_RULES

if TYPE_CHECKING:
    import typer


K_PAGE_PATH = Path("build") / "map" / "index.html"


@final
class WindowCommand:
    """Draws the map and opens it."""

    def add_to(self, app: "typer.Typer", session: MapSession, say: str) -> None:
        """Makes the window what *app* does by default."""
        import typer

        def open_map(
            context,
            out: Path | None = typer.Option(
                None, help="Write the page here instead of build/map/."
            ),
            no_open: bool = typer.Option(
                False, "--no-open", help="Write the page and open nothing."
            ),
        ) -> None:
            """Opens the map of the repository in a window."""
            if context.invoked_subcommand is not None:
                return
            evidence = session.evidence()
            with session.failing():
                findings = session.findings(evidence)
            page = out or session.project_root() / K_PAGE_PATH
            page.parent.mkdir(parents=True, exist_ok=True)
            page.write_text(MapPage(evidence, K_RULES, findings).render(), encoding="utf-8")
            session.report(f"map: {page}")
            if not no_open:
                session.window.open(page)

        # typer resolves annotations against module globals, where typer stays unimported.
        open_map.__annotations__["context"] = typer.Context
        app.callback()(open_map)
