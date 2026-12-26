# dead_program.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the programs that did not reach their end."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ...record.model import ProgramEnd, ProgramRun
from ..finding import Finding, Severity
from ..fleet import Fleet


@final
class DeadProgramRule:
    """Reports a crash, a failure or a time limit, and the row it struck at."""

    def find(self, fleet: Fleet) -> Iterable[Finding]:
        """Yields one finding for each program that died."""
        for device in fleet.devices:
            for run in device.measured.programs:
                if run.end.is_complete:
                    continue
                parts = [run.end.value.replace("_", " "), _place(run), run.exit_meaning,
                         run.errors[-1] if run.errors else ""]
                yield Finding(Severity.BROKEN, "dead program", device.label, run.program,
                              "; ".join(filter(None, parts)), program=run.program)


def _place(run: ProgramRun) -> str:
    """Returns where in its rows *run* died, as closely as it told."""
    if run.unfinished is not None:
        name = run.unfinished
        return f"at {name.operation} {name.dtype} {name.size}"
    if run.measurements:
        name = run.measurements[-1].name
        return f"after {name.operation} {name.dtype} {name.size}"
    return "before its first row"
