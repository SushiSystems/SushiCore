# sample_report.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Builds small hardware reports whose ceilings make every share a round number."""

from __future__ import annotations

from collections.abc import Sequence

from sushicore.hardware_report.analyse.fleet import Fleet, fleet_of
from sushicore.hardware_report.record.model import (
    Characteristic, Cost, Device, DeviceReport, HardwareReport, Machine, Measurement, ProgramEnd,
    ProgramRun, RowName, SuiteIdentity,
)

#: A device of 1e9 operations and 1e9 bytes per second that starts a kernel in 1e-5 seconds.
K_CEILINGS = (
    Characteristic("compute", "FLOP/s", 1e9, dtype="FLOAT32"),
    Characteristic("copy_bandwidth", "B/s", 1e9),
    Characteristic("launch", "s", 1e-5),
)


def row(operation: str = "Dot", dtype: str = "FLOAT32", size: int = 1024, *,
        seconds: Sequence[float] = (1.0, 1.0, 1.0), wall: Sequence[float] | None = None,
        cost: Cost | None = Cost(1e9, 0.0, 0.0), work: float = 1e9,
        dispatches: float = 1.0, variants: tuple[str, ...] = (),
        matrix_unit: bool = False, full_speed: bool = True) -> Measurement:
    """Returns a row timed on the device; its default cost takes one second at the ceiling."""
    return Measurement(RowName(operation, dtype, size), tuple(wall or seconds), tuple(seconds), work,
                       "GFLOP/s", 1e9, cost, dispatches, ("kernel",), variants, matrix_unit,
                       full_speed)


def run(*rows: Measurement, program: str = "level1",
        end: ProgramEnd = ProgramEnd.FINISHED, **rest: object) -> ProgramRun:
    """Returns one run of a program that measured *rows*."""
    return ProgramRun(program, end, 1.0, measurements=rows, **rest)


def device(*runs: ProgramRun, name: str = "Alpha", before: Sequence[Characteristic] = K_CEILINGS,
           after: Sequence[Characteristic] = (), facts: dict | None = None) -> DeviceReport:
    """Returns a device that ran *runs*."""
    described = Device(0, name, {"SELECTOR": "x:0"}, facts or {})
    return DeviceReport(described, tuple(before), tuple(after), runs)


def report(*devices: DeviceReport, machine: Machine = Machine("Linux", "6.1"), label: str = "",
           version: str = "1.0.0", unselected: tuple[Device, ...] = ()) -> HardwareReport:
    """Returns the report of one machine."""
    return HardwareReport("2026-01-02T03:04:05+00:00", SuiteIdentity("acme", version), machine,
                          devices, label, unselected=unselected)


def fleet(*devices: DeviceReport) -> Fleet:
    """Returns the fleet of one report with *devices*."""
    return fleet_of([report(*devices)])
