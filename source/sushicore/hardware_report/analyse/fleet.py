# fleet.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Puts the devices of any number of reports side by side, each row judged."""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection, Iterator, Sequence
from dataclasses import dataclass
from typing import final

from ..record.characteristic_names import CharacteristicName
from ..record.model import DeviceReport, HardwareReport, ProgramRun
from .ceilings import Ceilings
from .kernel_name import KernelName
from .row_analysis import RowAnalysis, RowAnalyst

#: The part of the best product rate of all programs that a program's device has to have shown.
K_FULL_SPEED = 0.75


@final
@dataclass(frozen=True, slots=True)
class FleetDevice:
    """Holds one device of one report under a label no other device of the fleet has.

    `rows` were measured at the device's full speed; `slowed` were not, so no rule compares them.
    """

    label: str
    report: HardwareReport
    measured: DeviceReport
    ceilings: Ceilings
    rows: tuple[RowAnalysis, ...]
    slowed: tuple[RowAnalysis, ...]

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
            slow_runs = _slow_runs(measured.programs)
            rows: list[RowAnalysis] = []
            slowed: list[RowAnalysis] = []
            for number, run in enumerate(measured.programs):
                for row in run.measurements:
                    kept = rows if row.full_speed and number not in slow_runs else slowed
                    kept.append(analyst.analyse(run.program, row))
            devices.append(FleetDevice(
                next(labels), report, measured, ceilings, tuple(rows), tuple(slowed)))
    return Fleet(tuple(reports), tuple(devices))


def _slow_runs(runs: Sequence[ProgramRun]) -> Collection[int]:
    """Returns the places of the programs whose device was slow from their start to their end.

    Such a program marks no row, since the slow speed is the best one it saw. Its product rate is
    far below what other programs reached with products of the same order.
    """
    rates = [(number, seen.size, seen.value) for number, run in enumerate(runs)
             for seen in run.characteristics if seen.name == CharacteristicName.PRODUCT_RATE]
    best: dict[int | None, float] = {}
    for _, order, rate in rates:
        best[order] = max(rate, best.get(order, 0.0))
    return {number for number, order, rate in rates if rate < K_FULL_SPEED * best[order]}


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
