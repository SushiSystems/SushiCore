# peak_forecast.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Forecasts the peak memory of a build unit from the units measured so far.

Standard library only: `build_gate.py` runs as a script and loads this file by its path.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable, Sequence, final

if TYPE_CHECKING:
    from .unit_peaks import UnitPeaks

#: Peaks assumed for an edge of a kind no build has measured, in megabytes.
K_DEFAULT_PEAK_MB = {"device_compile": 3200, "host_compile": 1000,
                     "device_link": 3500, "host_link": 1500}

#: A unit measured at another optimisation level is reserved at this multiple of that peak.
K_LEVEL_HEADROOM = 1.1

#: Measured units a folder must hold before they speak for a unit in it not seen yet.
K_NEAR_UNITS = 3

#: A new unit is reserved at this multiple of the peak that this share of the units near it stay under.
K_NEAR_SHARE = 0.9
K_NEAR_HEADROOM = 1.5

#: Units of a kind that must be measured before its measurements bound a unit not seen yet.
K_ENOUGH_UNITS = 10

#: With no units near it, a unit is reserved at this multiple of its kind's largest peak, at least this share of the default.
K_HEADROOM = 2.0
K_FLOOR_SHARE = 0.25


def forecast_peak(peaks: UnitPeaks, kind: str, key: str) -> int:
    """Return the peak to reserve for the unit *key* of *kind*, in megabytes.

    The first that is known decides: the unit's own peak, its peak at another optimisation level, the
    peaks of the units near it in the folder tree, then what its kind has shown. A link has no units
    near it, because the folder it writes to says nothing about what it links.
    """
    own = peaks.peak_of(key)
    if own is not None:
        return own
    elsewhere = peaks.at_other_levels(kind, key)
    if elsewhere:
        return int(K_LEVEL_HEADROOM * max(elsewhere))
    near = [] if kind.endswith("link") else peaks.near(kind, key, K_NEAR_UNITS)
    if near:
        return int(K_NEAR_HEADROOM * _peak_under(near, K_NEAR_SHARE))
    return _peak_of_a_kind(kind, peaks.count(kind), peaks.largest(kind))


@final
class ForecastWatch:
    """Keeps the forecast of one waiting unit in step with the peaks measured while it waits."""

    def __init__(self, kind: str, key: str, read: Callable[[], UnitPeaks],
                 changed_at: Callable[[], int | None]) -> None:
        """Hold the unit *key* of *kind*, how to *read* the peaks and when they *changed_at* last."""
        self._kind = kind
        self._key = key
        self._read = read
        self._changed_at = changed_at
        self._read_at: int | None = None
        self._peak: int | None = None
        self._measured = False

    def peak_mb(self) -> int:
        """Return the forecast; it is made again when the peaks changed and the unit has none of its own."""
        changed_at = self._changed_at()
        if self._peak is not None and (self._measured or changed_at == self._read_at):
            return self._peak
        self._read_at = changed_at
        peaks = self._read()
        self._measured = peaks.peak_of(self._key) is not None
        self._peak = forecast_peak(peaks, self._kind, self._key)
        return self._peak


def _peak_under(measured: Sequence[int], share: float) -> int:
    """Return the peak *share* of *measured* stay under, the largest when they are few."""
    return sorted(measured)[min(len(measured) - 1, int(share * len(measured)))]


def _peak_of_a_kind(kind: str, units: int, largest: int) -> int:
    """Return the peak to reserve for a unit of which only its *kind* is known.

    While few units are measured it is the larger of the default and the largest peak. After that it
    is K_HEADROOM times the largest peak, never above the default nor below the largest peak.
    """
    default = K_DEFAULT_PEAK_MB[kind]
    if units < K_ENOUGH_UNITS:
        return max(default, largest)
    headroom = max(K_HEADROOM * largest, K_FLOOR_SHARE * default)
    return max(largest, int(min(default, headroom)))
