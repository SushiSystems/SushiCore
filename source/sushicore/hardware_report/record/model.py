# model.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Defines the plain data a hardware report is made of."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import final

#: A value a device states about itself: a number, a yes or no, a text, or a list of numbers or texts.
Fact = bool | int | float | str | tuple[int | float | str, ...]


class ProgramEnd(StrEnum):
    """Names how one run of a benchmark program ended.

    `FAULT_AT_EXIT` is a program that wrote its last row and its end, and died or hung while it closed.
    """

    FINISHED = "finished"
    FAULT_AT_EXIT = "fault_at_exit"
    FAILED = "failed"
    CRASHED = "crashed"
    TIMED_OUT = "timed_out"
    NOT_STARTED = "not_started"

    @property
    def is_complete(self) -> bool:
        """Returns whether the program left every row it has."""
        return self in (ProgramEnd.FINISHED, ProgramEnd.FAULT_AT_EXIT)


@final
@dataclass(frozen=True, slots=True)
class RowName:
    """Names one row of a benchmark: the operation, its element type and its size."""

    operation: str
    dtype: str
    size: int


@final
@dataclass(frozen=True, slots=True)
class Cost:
    """Holds the work one iteration of a row states: its operations and the bytes it moves."""

    operations: float
    read_bytes: float
    written_bytes: float

    @property
    def moved_bytes(self) -> float:
        """Returns the bytes read and the bytes written together."""
        return self.read_bytes + self.written_bytes

    @property
    def least_working_set(self) -> float:
        """Returns the fewest bytes the row can touch: it may write where it has read."""
        return max(self.read_bytes, self.written_bytes)


@final
@dataclass(frozen=True, slots=True)
class Measurement:
    """Holds every timed sample of one row, with the work an iteration did and the kernels it ran.

    `wall_s` is timed on the host around recording and run; `device_s` is the span of the kernels on
    the device clock, empty where the device has no such clock. `matrix_unit` says that a kernel
    computed on the device's matrix units, `full_speed` that the device kept its best speed.
    """

    name: RowName
    wall_s: tuple[float, ...]
    device_s: tuple[float, ...]
    work: float
    rate_unit: str
    rate_scale: float
    cost: Cost | None = None
    dispatches: float = 0.0
    kernels: tuple[str, ...] = ()
    variants: tuple[str, ...] = ()
    matrix_unit: bool = False
    full_speed: bool = True


@final
@dataclass(frozen=True, slots=True)
class Skip:
    """Holds a row a device could not run, and why."""

    operation: str
    dtype: str
    reason: str


@final
@dataclass(frozen=True, slots=True)
class Characteristic:
    """Holds one measured property of a device: a rate or a time, at one element type or size."""

    name: str
    unit: str
    value: float
    dtype: str | None = None
    size: int | None = None
    samples: tuple[float, ...] = ()


@final
@dataclass(frozen=True, slots=True)
class Device:
    """Holds what a device states about itself and the variables that pin a process to it."""

    index: int
    name: str
    selection: Mapping[str, str] = field(default_factory=dict)
    facts: Mapping[str, Fact] = field(default_factory=dict)


@final
@dataclass(frozen=True, slots=True)
class ProgramRun:
    """Holds one run of one benchmark program on one device, how it ended included.

    `unfinished` names the row that was running when the program died, where the program told it.
    `characteristics` are the properties of the device the program saw while it ran.
    """

    program: str
    end: ProgramEnd
    seconds: float
    exit_code: int | None = None
    exit_meaning: str = ""
    measurements: tuple[Measurement, ...] = ()
    skips: tuple[Skip, ...] = ()
    errors: tuple[str, ...] = ()
    unfinished: RowName | None = None
    last_lines: tuple[str, ...] = ()
    characteristics: tuple[Characteristic, ...] = ()


@final
@dataclass(frozen=True, slots=True)
class DeviceReport:
    """Holds everything measured on one device; `after` repeats part of `before` at the end."""

    device: Device
    before: tuple[Characteristic, ...] = ()
    after: tuple[Characteristic, ...] = ()
    programs: tuple[ProgramRun, ...] = ()


@final
@dataclass(frozen=True, slots=True)
class Cache:
    """Holds the size of one level of a processor's cache, summed over the processor."""

    level: int
    size_bytes: int


@final
@dataclass(frozen=True, slots=True)
class Processor:
    """Holds what the operating system states about the processor; 0 and "" stand for not known."""

    name: str = ""
    vendor: str = ""
    architecture: str = ""
    cores: int = 0
    threads: int = 0
    max_mhz: int = 0
    caches: tuple[Cache, ...] = ()
    features: tuple[str, ...] = ()


@final
@dataclass(frozen=True, slots=True)
class DisplayAdapter:
    """Holds one display adapter as the operating system lists it, measured or not."""

    name: str
    vendor_id: str = ""
    device_id: str = ""
    driver: str = ""


@final
@dataclass(frozen=True, slots=True)
class Machine:
    """Holds the machine around the devices; nothing in it names its owner or its serial numbers."""

    system: str
    system_version: str
    processor: Processor = Processor()
    memory_bytes: int = 0
    memory_mhz: int = 0
    memory_modules: int = 0
    adapters: tuple[DisplayAdapter, ...] = ()
    on_battery: bool | None = None


@final
@dataclass(frozen=True, slots=True)
class SuiteIdentity:
    """Names the benchmarks a report was made with, so that two reports can be told comparable."""

    project: str
    version: str
    revision: str = ""


@final
@dataclass(frozen=True, slots=True)
class HardwareReport:
    """Holds one machine's report: the machine, its devices and every program's run on them.

    `unselected` holds the devices the programs can use and the person left out.
    """

    created: str
    suite: SuiteIdentity
    machine: Machine
    devices: tuple[DeviceReport, ...] = ()
    label: str = ""
    problems: tuple[str, ...] = ()
    unselected: tuple[Device, ...] = ()
