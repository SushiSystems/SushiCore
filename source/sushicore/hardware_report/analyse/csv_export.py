# csv_export.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Writes a fleet as flat tables, one CSV text to a table."""

from __future__ import annotations

import csv
import io
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from .finding import Finding
from .fleet import Fleet, FleetDevice

K_ROW_COLUMNS = (
    "device", "report", "suite_version", "program", "operation", "dtype", "size", "seconds",
    "wall_seconds", "spread", "rate", "rate_unit", "operations", "read_bytes", "written_bytes",
    "dispatches", "limit", "share_of_ceiling", "host_share", "launch_share", "variants", "kernels",
    "full_speed",
)
K_CHARACTERISTIC_COLUMNS = ("device", "report", "when", "name", "dtype", "size", "value", "unit")
K_FACT_COLUMNS = ("device", "report", "fact", "value")
K_FINDING_COLUMNS = ("severity", "rule", "device", "program", "subject", "message", "weight")


def csv_tables(fleet: Fleet, findings: Sequence[Finding]) -> dict[str, str]:
    """Returns the text of each table by its file name; a value that is not known is empty."""
    return {
        "measurements.csv": _table(K_ROW_COLUMNS, _rows(fleet)),
        "characteristics.csv": _table(K_CHARACTERISTIC_COLUMNS, _characteristics(fleet)),
        "devices.csv": _table(K_FACT_COLUMNS, _facts(fleet)),
        "findings.csv": _table(K_FINDING_COLUMNS, (
            {**{key: getattr(finding, key) for key in K_FINDING_COLUMNS},
             "severity": finding.severity.name.lower()} for finding in findings)),
    }


def _table(columns: Sequence[str], rows: Iterable[Mapping[str, Any]]) -> str:
    """Returns *rows* as CSV under a header line."""
    text = io.StringIO()
    writer = csv.DictWriter(text, columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return text.getvalue()


def _origin(device: FleetDevice) -> dict[str, Any]:
    """Returns the columns that say which device of which report a row is from."""
    return {"device": device.label, "report": device.report.label or device.report.created}


def _rows(fleet: Fleet) -> Iterable[dict[str, Any]]:
    """Yields every judged row."""
    for device in fleet.devices:
        for judged in (*device.rows, *device.slowed):
            row = judged.row
            yield {
                **_origin(device),
                "suite_version": device.report.suite.version,
                "program": judged.program,
                "operation": row.name.operation, "dtype": row.name.dtype, "size": row.name.size,
                "seconds": judged.seconds, "wall_seconds": judged.wall_seconds,
                "spread": judged.spread, "rate": judged.rate, "rate_unit": row.rate_unit,
                "operations": row.cost.operations if row.cost else None,
                "read_bytes": row.cost.read_bytes if row.cost else None,
                "written_bytes": row.cost.written_bytes if row.cost else None,
                "dispatches": row.dispatches, "limit": judged.limit.value,
                "share_of_ceiling": judged.share, "host_share": judged.host_share,
                "launch_share": judged.launch_share,
                "variants": " ".join(row.variants), "kernels": " ".join(row.kernels),
                "full_speed": row.full_speed,
            }


def _characteristics(fleet: Fleet) -> Iterable[dict[str, Any]]:
    """Yields what was measured of each device, before the suite and after it."""
    for device in fleet.devices:
        for when, measured in (("before", device.measured.before), ("after", device.measured.after)):
            for c in measured:
                yield {**_origin(device), "when": when, "name": c.name, "dtype": c.dtype,
                       "size": c.size, "value": c.value, "unit": c.unit}


def _facts(fleet: Fleet) -> Iterable[dict[str, Any]]:
    """Yields what each device states about itself."""
    for device in fleet.devices:
        for fact, value in device.measured.device.facts.items():
            text = " ".join(map(str, value)) if isinstance(value, tuple) else value
            yield {**_origin(device), "fact": fact, "value": text}
