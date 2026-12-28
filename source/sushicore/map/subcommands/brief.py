# brief.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Declares `map brief`."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, final

from ..map_session import MapSession
from ..module_brief import brief_lines, brief_payload

if TYPE_CHECKING:
    import typer


@final
class BriefCommand:
    """Tells what to know before changing one module."""

    def add_to(self, app: "typer.Typer", session: MapSession, say: str) -> None:
        """Declares `brief` on *app*."""
        import typer

        @app.command(
            help="Tell what to know before changing a module.", epilog=f"{say} brief core --json"
        )
        def brief(
            module: str = typer.Argument(..., help="A module name or its folder."),
            as_json: bool = typer.Option(False, "--json", help="Print JSON, for an agent."),
        ) -> None:
            """Prints the place of *module*: its tier, users, needs, entry files and findings."""
            evidence = session.evidence()
            with session.failing():
                found = evidence.analysis.find(module)
                findings = session.findings(evidence)
            payload = brief_payload(evidence, found, findings.standing)
            lines = [json.dumps(payload, indent=2)] if as_json else brief_lines(payload)
            for line in lines:
                session.report(line)
