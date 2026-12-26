# fault_at_exit.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds devices whose programs die after their work is done."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ...record.model import ProgramEnd
from ..finding import Finding, Severity
from ..fleet import Fleet


@final
class FaultAtExitRule:
    """Reports the programs that wrote every row and failed while they closed, as a driver can."""

    def find(self, fleet: Fleet) -> Iterable[Finding]:
        """Yields one finding for each device with such a program."""
        for device in fleet.devices:
            runs = device.measured.programs
            faults = [run for run in runs if run.end is ProgramEnd.FAULT_AT_EXIT]
            if faults:
                told = next((run.exit_meaning for run in faults if run.exit_meaning), "")
                yield Finding(
                    Severity.NOTE, "fault at exit", device.label, "whole device",
                    "; ".join(filter(None, (f"{len(faults)} of {len(runs)} programs failed while they "
                                            "closed, with every row written", told))))
