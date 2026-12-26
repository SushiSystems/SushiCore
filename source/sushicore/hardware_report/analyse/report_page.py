# report_page.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Renders a fleet and its findings as one self-contained HTML page."""

from __future__ import annotations

import html
import json
from collections.abc import Sequence
from importlib import resources
from typing import Any, final

from .finding import Finding
from .fleet import Fleet, FleetDevice
from .kernel_name import KernelName
from .row_analysis import RowAnalysis

#: The page's scripts, in the order one may use another; `app.js` starts the page.
K_SCRIPTS = (
    "format.js", "log_scale.js", "report_data.js", "dom.js", "tooltip.js", "line_chart.js",
    "roofline_chart.js", "kernel_grid.js", "kernel_detail.js", "device_table.js",
    "findings_list.js", "app.js",
)


@final
class ReportPage:
    """Writes the page of any number of reports; it needs no server and no network."""

    def __init__(self, fleet: Fleet, findings: Sequence[Finding], title: str) -> None:
        """Keeps what the page shows."""
        self._fleet = fleet
        self._findings = findings
        self._title = title

    def render(self) -> str:
        """Returns the whole page as HTML text."""
        payload = json.dumps(self.payload(), separators=(",", ":"), ensure_ascii=False)
        page = _asset("page.html").replace("__TITLE__", html.escape(self._title))
        page = page.replace("__STYLE__", _asset("page.css"), 1)
        page = page.replace("__SCRIPT__", "\n".join(_asset(name) for name in K_SCRIPTS), 1)
        return page.replace("__DATA__", payload.replace("</", "<\\/"), 1)

    def payload(self) -> dict[str, Any]:
        """Returns what the page's scripts read: the devices with their rows, and the findings."""
        return {
            "devices": [_device(device) for device in self._fleet.devices],
            "findings": [
                {"severity": finding.severity.name.lower(), "rule": finding.rule,
                 "device": finding.device, "subject": finding.subject, "message": finding.message}
                for finding in self._findings
            ],
        }


def _device(device: FleetDevice) -> dict[str, Any]:
    """Returns one device as the scripts read it."""
    machine = device.report.machine
    return {
        "label": device.label,
        "machine": ", ".join(filter(None, (device.report.label, machine.processor.name,
                                           machine.system))),
        "facts": dict(device.measured.device.facts),
        "characteristics": [
            {"name": c.name, "dtype": c.dtype, "size": c.size, "value": c.value}
            for c in device.measured.before
        ],
        "programs": [{"program": run.program, "end": run.end.value, "complete": run.end.is_complete}
                     for run in device.measured.programs],
        "skips": [{"kernel": str(KernelName(run.program, skip.operation, skip.dtype)),
                   "reason": skip.reason}
                  for run in device.measured.programs for skip in run.skips],
        "rows": [_row(row) for row in device.rows],
    }


def _row(judged: RowAnalysis) -> dict[str, Any]:
    """Returns one judged row as the scripts read it."""
    row = judged.row
    return {
        "kernel": str(judged.kernel), "dtype": row.name.dtype, "size": row.name.size,
        "seconds": judged.seconds, "clocked": bool(row.device_s), "rate": judged.rate,
        "unit": row.rate_unit, "share": judged.share, "limit": judged.limit.value,
        "hostShare": judged.host_share, "spread": judged.spread, "dispatches": row.dispatches,
        "operations": row.cost.operations if row.cost else 0,
        "bytes": row.cost.moved_bytes if row.cost else 0,
        "variants": list(row.variants), "names": list(row.kernels),
    }


def _asset(name: str) -> str:
    """Returns the text of one file of the package's `assets` folder."""
    return (resources.files(__package__) / "assets" / name).read_text(encoding="utf-8")
