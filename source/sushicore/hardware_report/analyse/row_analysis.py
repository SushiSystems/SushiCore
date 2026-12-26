# row_analysis.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Judges one measured row against the ceilings of its device: the roofline model in time."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from statistics import median, quantiles
from typing import final

from ..record.model import Measurement
from .ceilings import Ceilings
from .kernel_name import KernelName


class Limit(StrEnum):
    """Names what keeps a perfect kernel from finishing a row sooner."""

    COMPUTE = "compute"
    MATRIX_UNIT = "matrix unit"
    MEMORY = "memory"
    LAUNCH = "launch"
    UNKNOWN = "unknown"


@final
@dataclass(frozen=True, slots=True)
class RowAnalysis:
    """Holds what one row reached and what its device allows.

    `share` is the time a perfect kernel needs over the time the row took, so 1 is the ceiling. It
    is None where the row states no cost or the device has no measured ceiling for it.
    """

    program: str
    row: Measurement
    seconds: float
    wall_seconds: float
    spread: float
    limit: Limit
    compute_seconds: float | None
    memory_seconds: float | None
    launch_seconds: float | None
    share: float | None

    @property
    def kernel(self) -> KernelName:
        """Returns the name the rows of this kernel share at every size."""
        return KernelName(self.program, self.row.name.operation, self.row.name.dtype)

    @property
    def rate(self) -> float:
        """Returns the work done per second, in the unit the row names."""
        return self.row.work / self.row.rate_scale / self.seconds if self.seconds > 0 else 0.0

    @property
    def host_share(self) -> float | None:
        """Returns the part of the wall time the device did not work, or None without its clock."""
        if not self.row.device_s or self.wall_seconds <= 0:
            return None
        return max(0.0, 1.0 - self.seconds / self.wall_seconds)

    @property
    def launch_share(self) -> float | None:
        """Returns the part of the time that starting the kernels takes, or None when not known."""
        if self.launch_seconds is None or self.seconds <= 0:
            return None
        return min(1.0, self.launch_seconds / self.seconds)


@final
class RowAnalyst:
    """Judges the rows of one device."""

    def __init__(self, ceilings: Ceilings) -> None:
        """Keeps the ceilings of the device."""
        self._ceilings = ceilings

    def analyse(self, program: str, row: Measurement) -> RowAnalysis:
        """Returns what *row* of *program* reached and what the device allows."""
        samples = row.device_s or row.wall_s
        seconds = median(samples)
        compute, memory = self._perfect_times(row)
        floor = self._ceilings.launch_seconds
        launch = row.dispatches * floor if floor and row.dispatches > 0 else None
        work = max(compute or 0.0, memory or 0.0)
        return RowAnalysis(
            program, row, seconds, median(row.wall_s), relative_spread(samples),
            _limit(row, compute, memory, launch), compute, memory, launch,
            work / seconds if work > 0 and seconds > 0 else None,
        )

    def _perfect_times(self, row: Measurement) -> tuple[float | None, float | None]:
        """Returns the seconds the row's operations and its bytes need at the ceilings.

        Neither is known for a row on matrix units whose rate was not measured: its operations bind
        it, and a share of the bandwidth alone would say nothing.
        """
        cost = row.cost
        if cost is None:
            return None, None
        rate = self._ceilings.operations_per_second(row.name.dtype)
        if row.matrix_unit:
            rate = self._ceilings.matrix_operations_per_second(row.name.dtype)
            if rate is None:
                return None, None
        bandwidth = self._ceilings.bytes_per_second(cost.least_working_set)
        return (cost.operations / rate if rate and cost.operations > 0 else None,
                cost.moved_bytes / bandwidth if bandwidth and cost.moved_bytes > 0 else None)


def relative_spread(samples: Sequence[float]) -> float:
    """Returns the distance between the quartiles over the median; 0 for fewer than two samples."""
    if len(samples) < 2 or median(samples) <= 0:
        return 0.0
    low, _, high = quantiles(samples, n=4, method="inclusive")
    return (high - low) / median(samples)


def _limit(row: Measurement, compute: float | None, memory: float | None,
           launch: float | None) -> Limit:
    """Returns what the longest of the three times belongs to; work must be known to name one."""
    if compute is None and memory is None:
        return Limit.UNKNOWN
    units = Limit.MATRIX_UNIT if row.matrix_unit else Limit.COMPUTE
    times = {units: compute or 0.0, Limit.MEMORY: memory or 0.0, Limit.LAUNCH: launch or 0.0}
    return max(times, key=lambda limit: times[limit])
