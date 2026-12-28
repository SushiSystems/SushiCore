# problems.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Declares `map problems`."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, final

from ..map_session import MapSession
from ..problem_finder import chosen_rules, has_violation
from ..problem_report import about_module, report_lines, report_payload

if TYPE_CHECKING:
    import typer


@final
class ProblemsCommand:
    """Lists what the rules find."""

    def add_to(self, app: "typer.Typer", session: MapSession, say: str) -> None:
        """Declares `problems` on *app*."""
        import typer

        @app.command(
            help="List what is broken, unused or worth changing.", epilog=f"{say} problems --all"
        )
        def problems(
            module: str | None = typer.Argument(None, help="Only what names this module."),
            rule: list[str] = typer.Option(
                [], "--rule", help="Only this rule; may be given more than once."
            ),
            every: bool = typer.Option(
                False, "--all", help="Print every finding and every line of it."
            ),
            as_json: bool = typer.Option(False, "--json", help="Print JSON, for an agent."),
            check: bool = typer.Option(
                False, "--check", help="Exit with status 1 when there is a violation."
            ),
        ) -> None:
            """Lists where the module graph is in trouble and what to do about it."""
            evidence = session.evidence()
            with session.failing():
                rules = chosen_rules(rule)
                named = evidence.analysis.find(module).directory if module else ""
                found = about_module(session.findings(evidence, rules), named)
            if as_json:
                payload = report_payload(evidence.repository.name, rules, found)
                session.report(json.dumps(payload, indent=2))
            else:
                for line in report_lines(rules, found, every=every):
                    session.report(line)
            if check and has_violation(found.standing):
                raise typer.Exit(1)
