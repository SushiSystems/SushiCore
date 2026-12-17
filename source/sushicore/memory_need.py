# memory_need.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Says how much more memory the running edges and one more may take from here.

Standard library only: `build_gate.py` runs as a script and loads this file by its path.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Sequence

if TYPE_CHECKING:
    from .edge_memory import HeldMemory

#: The share of their growth that every edge but the one with the most left is expected to take at once.
K_OVERLAP = 0.6

#: An edge that went over its reservation is expected to reach this multiple of its peak so far.
K_OUTGROWN = 1.5


def growth_left(reserved: int, held: HeldMemory | None) -> int:
    """Return how much an edge reserved at *reserved* may still take beside what it holds now.

    An edge the system says nothing about may still take its whole reservation.
    """
    if held is None:
        return reserved
    expected = reserved if held.peak <= reserved else int(K_OUTGROWN * held.peak)
    return max(0, expected - held.now)


def memory_need(growths: Sequence[int]) -> int:
    """Return the memory to find free for edges that may each still take one of *growths*.

    The largest growth counts in full and the others at K_OVERLAP, since edges seldom peak together.
    """
    largest = max(growths, default=0)
    return largest + int(K_OVERLAP * (sum(growths) - largest))
