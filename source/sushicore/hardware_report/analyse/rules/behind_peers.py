# behind_peers.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the kernels that use one device worse than they use another."""

from __future__ import annotations

from collections.abc import Iterable
from typing import final

from ..finding import Finding, Severity
from ..fleet import Fleet, FleetDevice
from ..percentage import percentage
from ..kernel_name import KernelName
from ..row_analysis import Limit, RowAnalysis

#: A kernel is behind when its share of the ceiling is below this part of the best peer's.
K_BEHIND = 0.5

#: A kernel and a size: the rows two devices are compared at.
PeerRow = tuple[KernelName, int]


@final
class BehindPeersRule:
    """Compares shares of each device's own ceiling, so a small device is not behind for its size."""

    def find(self, fleet: Fleet) -> Iterable[Finding]:
        """Yields, for each kernel and device, the size at which it is furthest behind."""
        best: dict[PeerRow, tuple[float, str]] = {}
        for device in fleet.devices:
            for row in device.rows:
                if _comparable(row) and (row.share or 0.0) > best.get(_peer(row), (0.0, ""))[0]:
                    best[_peer(row)] = (row.share or 0.0, device.label)
        for device in fleet.devices:
            yield from self._behind(device, best)

    def _behind(self, device: FleetDevice,
                best: dict[PeerRow, tuple[float, str]]) -> Iterable[Finding]:
        """Yields the kernels of one device that are behind the *best* share of their rows."""
        for kernel, rows in device.kernels().items():
            gaps = [((row.share or 0.0) / best[_peer(row)][0], row) for row in rows
                    if _comparable(row)]
            if not gaps:
                continue
            gap, row = min(gaps, key=lambda pair: pair[0])
            if gap >= K_BEHIND:
                continue
            share, peer = best[_peer(row)]
            yield Finding(
                Severity.SLOW, "behind peers", device.label, str(kernel),
                f"{percentage(row.share or 0.0)} of its ceiling at size {row.row.name.size}, "
                f"where {peer} reaches {percentage(share)}", weight=1.0 - gap, program=row.program)


def _peer(row: RowAnalysis) -> PeerRow:
    """Returns what names the same row on another device."""
    return row.kernel, row.row.name.size


def _comparable(row: RowAnalysis) -> bool:
    """Returns whether the row's share says how good its kernel is."""
    return bool(row.share) and row.limit is not Limit.LAUNCH
