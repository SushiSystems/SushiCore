# fleet.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Puts the devices of any number of reports side by side, each row judged."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from typing import final

from ..record.model import DeviceReport, HardwareReport
from .ceilings import Ceilings
from .kernel_name import KernelName
from .row_analysis import RowAnalysis, RowAnalyst


@final
@dataclass(frozen=True, slots=True)
class FleetDevice:
    """Holds one device of one report under a label no other device of the fleet has."""

    label: str
    report: HardwareReport
    measured: DeviceReport
    ceilings: Ceilings
    rows: tuple[RowAnalysis, ...]

    def kernels(self) -> dict[KernelName, list[RowAnalysis]]:
        """Returns the rows of each kernel, the smallest size first."""
        found: dict[KernelName, list[RowAnalysis]] = {}
        for row in self.rows:
            found.setdefault(row.kernel, []).append(row)
        for rows in found.values():
            rows.sort(key=lambda row: row.row.name.size)
        return found


@final
@dataclass(frozen=True, slots=True)
class Fleet:
    """Holds the reports and their devices, in the order they were given."""

    reports: tuple[HardwareReport, ...]
    devices: tuple[FleetDevice, ...]


def fleet_of(reports: Sequence[HardwareReport]) -> Fleet:
    """Returns the devices of *reports*, every row judged against its own device."""
    labels = iter(_labels(reports))
    devices = []
    for report in reports:
        for measured in report.devices:
            ceilings = Ceilings(measured.before)
            analyst = RowAnalyst(ceilings)
            rows = tuple(analyst.analyse(run.program, row)
                         for run in measured.programs for row in run.measurements)
            devices.append(FleetDevice(next(labels), report, measured, ceilings, rows))
    return Fleet(tuple(reports), tuple(devices))


def _labels(reports: Sequence[HardwareReport]) -> Iterator[str]:
    """Yields a label for each device: its name, and what tells two devices of one name apart."""
    pairs = [(report, measured.device.name) for report in reports for measured in report.devices]
    names = Counter(name for _, name in pairs)
    seen: Counter[str] = Counter()
    for report, name in pairs:
        label = name
        if names[name] > 1:
            label = f"{name} ({report.label or report.suite.version})"
        seen[label] += 1
        yield label if seen[label] == 1 else f"{label} #{seen[label]}"
