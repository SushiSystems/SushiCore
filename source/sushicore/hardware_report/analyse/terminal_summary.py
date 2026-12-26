# terminal_summary.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Says in a few lines what a fleet holds and where its trouble is."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from ..record.characteristic_names import CharacteristicName
from ..record.model import ProgramEnd
from .finding import Finding, Severity
from .fleet import Fleet, FleetDevice

K_SHOWN = 12
K_PREFIXES = ((1e15, "P"), (1e12, "T"), (1e9, "G"), (1e6, "M"), (1e3, "K"))
K_HEADINGS = {Severity.BROKEN: "Broken", Severity.SLOW: "Slow", Severity.NOTE: "Worth knowing"}


def summary_lines(fleet: Fleet, findings: Sequence[Finding],
                  shown: int | None = K_SHOWN) -> Iterable[str]:
    """Yields the lines, at most *shown* findings of each severity, or all of them for None."""
    for device in fleet.devices:
        yield device.label
        yield f"  {_programs(device)}"
        ceilings = ", ".join(_ceilings(device))
        if ceilings:
            yield f"  {ceilings}"
    for severity, heading in K_HEADINGS.items():
        chosen = [finding for finding in findings if finding.severity is severity]
        if not chosen:
            continue
        yield ""
        yield f"{heading}: {len(chosen)}"
        for finding in chosen[:shown]:
            yield f"  {finding.device} | {finding.subject}: {finding.message}  [{finding.rule}]"
        if shown is not None and len(chosen) > shown:
            yield f"  ... {len(chosen) - shown} more; --all prints them"


def _programs(device: FleetDevice) -> str:
    """Returns how many programs ran and how many rows they left."""
    runs = device.measured.programs
    finished = sum(run.end.is_complete for run in runs)
    skipped = sum(len(run.skips) for run in runs)
    return (f"{finished} of {len(runs)} programs finished, {len(device.rows)} rows, "
            f"{skipped} skipped")


def _rate(value: float) -> str:
    """Returns three digits of a rate, a space and the letter of its decimal prefix."""
    size, letter = next(((s, l) for s, l in K_PREFIXES if value >= s), (1.0, ""))
    return f"{float(f'{value / size:.3g}'):g} {letter}"


def _ceilings(device: FleetDevice) -> Iterable[str]:
    """Yields the compute, bandwidth and launch ceilings the device was measured at."""
    copies = [c for c in device.measured.before if c.name == CharacteristicName.COPY_BANDWIDTH]
    largest = max(copies, key=lambda copy: copy.size or 0, default=None)
    for c in device.measured.before:
        if c.name == CharacteristicName.COMPUTE:
            yield f"{c.dtype} {_rate(c.value)}FLOP/s"
        elif c.name == CharacteristicName.MATRIX_COMPUTE:
            yield f"{c.dtype} on matrix units {_rate(c.value)}FLOP/s"
        elif c is largest:
            yield f"copy {_rate(c.value)}B/s"
        elif c.name == CharacteristicName.LAUNCH:
            yield f"launch {c.value * 1e6:.3g} us"
