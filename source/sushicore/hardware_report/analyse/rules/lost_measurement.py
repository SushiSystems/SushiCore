# lost_measurement.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds what a collection could not measure."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ..finding import Finding, Severity
from ..fleet import Fleet


@final
class LostMeasurementRule:
    """Reports each problem a collection wrote down, such as a device property without a value."""

    def find(self, fleet: Fleet) -> Iterable[Finding]:
        """Yields one finding for each problem of each report."""
        for report in fleet.reports:
            for problem in report.problems:
                yield Finding(Severity.NOTE, "lost measurement", report.label or report.created,
                              "whole machine", problem)
