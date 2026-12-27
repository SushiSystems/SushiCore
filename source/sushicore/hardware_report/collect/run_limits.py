# run_limits.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Says how long a benchmark program may run, and how long it may leave no result."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

K_DEFAULT_TIMEOUT = 900.0
#: Twice what the slowest row of a two-core integrated GPU took, its warm-up included.
K_DEFAULT_SILENCE = 180.0


@final
@dataclass(frozen=True, slots=True)
class RunLimits:
    """Holds the seconds one program may run in all, and may run without a new result."""

    whole: float = K_DEFAULT_TIMEOUT
    silence: float = K_DEFAULT_SILENCE


@final
class Patience:
    """Watches one run: a program that stopped writing results has met a kernel that does not end."""

    def __init__(self, limits: RunLimits, now: float) -> None:
        """Starts the watch at the time *now*, with nothing written."""
        self._limits = limits
        self._begun = now
        self._heard = now
        self._written = 0

    def lost(self, now: float, written: int) -> str:
        """Returns why the program is to be stopped at *now*, or an empty text to let it run.

        Args:
            now: The time, in the seconds of the clock the watch began with.
            written: The bytes of results the program has written so far.
        """
        if written != self._written:
            self._written, self._heard = written, now
        if now - self._begun >= self._limits.whole:
            return f"stopped after {self._limits.whole:g} s, the limit of one program"
        if now - self._heard >= self._limits.silence:
            return f"stopped after {self._limits.silence:g} s without a new result"
        return ""
