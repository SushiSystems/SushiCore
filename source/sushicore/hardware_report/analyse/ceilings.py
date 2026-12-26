# ceilings.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Answers from a device's measured characteristics what the fastest possible kernel would reach."""

from __future__ import annotations

from collections.abc import Sequence
from typing import final

from ..record.characteristic_names import K_REAL_DTYPES, K_WIDENING, CharacteristicName
from ..record.model import Characteristic


@final
class Ceilings:
    """Holds the compute rate, the bandwidth and the launch cost one device was measured at."""

    def __init__(self, measured: Sequence[Characteristic]) -> None:
        """Keeps the characteristics of one device."""
        self._compute = _by_dtype(measured, CharacteristicName.COMPUTE)
        self._matrix = _by_dtype(measured, CharacteristicName.MATRIX_COMPUTE)
        self._curves = [_by_size(measured, CharacteristicName.READ_BANDWIDTH),
                        _by_size(measured, CharacteristicName.COPY_BANDWIDTH)]
        self._launch = min((c.value for c in measured if c.name == CharacteristicName.LAUNCH),
                           default=0.0)

    def operations_per_second(self, dtype: str) -> float | None:
        """Returns the compute ceiling of the element type, or None when it was not measured.

        A kernel may compute in a wider type, so the ceiling is the best rate of the type and those.
        """
        real = K_REAL_DTYPES.get(dtype, dtype)
        allowed = K_WIDENING[K_WIDENING.index(real):] if real in K_WIDENING else (real,)
        return max((self._compute[one] for one in allowed if one in self._compute), default=None)

    def matrix_operations_per_second(self, dtype: str) -> float | None:
        """Returns what the matrix units reach in the element type, or None when not measured."""
        return self._matrix.get(K_REAL_DTYPES.get(dtype, dtype))

    def bytes_per_second(self, working_set: float) -> float | None:
        """Returns the best bandwidth measured over at least *working_set* bytes, or None.

        A small working set fits a faster cache, so its ceiling is at least that of a larger one. A
        set past the last size of a curve gets the rate at that size.
        """
        rates = [rate for curve in self._curves if curve
                 for size, rate in curve if size >= working_set or size == curve[-1][0]]
        return max(rates, default=None)

    @property
    def launch_seconds(self) -> float | None:
        """Returns the device time of an empty kernel, or None when it was not measured."""
        return self._launch or None


def _by_dtype(measured: Sequence[Characteristic], name: CharacteristicName) -> dict[str, float]:
    """Returns the rates of one characteristic by element type."""
    return {c.dtype: c.value for c in measured if c.name == name and c.dtype and c.value > 0}


def _by_size(measured: Sequence[Characteristic],
             name: CharacteristicName) -> list[tuple[int, float]]:
    """Returns the rates of one characteristic from its smallest working set to its largest."""
    return sorted((c.size or 0, c.value) for c in measured if c.name == name and c.value > 0)
