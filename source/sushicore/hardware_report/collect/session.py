# session.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Collects one report into a file, which is written anew after every program."""

from __future__ import annotations

import re
import tempfile
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

from ..record.model import HardwareReport
from ..record.report_file import K_REPORT_SUFFIX, write_report
from .collector import CollectOptions, Collector
from .machine_probe import MachineProbe, current_probe
from .program_launcher import ProcessLauncher, ProgramLauncher, quiet_crash_windows
from .redactor import machine_redactor
from .suite import BenchSuite


def collect_to_file(suite: BenchSuite, folder: Path, options: CollectOptions,
                    say: Callable[[str], None], *, launcher: ProgramLauncher | None = None,
                    probe: MachineProbe | None = None, now: datetime | None = None) -> Path:
    """Runs *suite* on this machine and returns the report file it wrote into *folder*.

    The file is complete after every program, so an interrupted collection leaves what it reached.

    Args:
        suite: The programs to run.
        folder: Where the file goes; made when it is absent.
        options: What the collection leaves out, and the name the report carries.
        say: Tells the person at the machine what runs.
        launcher: Runs one program; a child process by default.
        probe: Reads the machine; the running system's by default.
        now: The time of the report; the current one by default.

    Raises:
        SuiteError: No device was found, or the options name something there is not.
    """
    quiet_crash_windows()
    moment = now or datetime.now(timezone.utc)
    folder.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    def save(report: HardwareReport) -> None:
        """Writes *report* beside its last state, then puts it in the place of that state."""
        path = folder / _file_name(report, moment)
        draft = path.with_name(path.name + ".part")
        draft.write_text(write_report(report), encoding="utf-8", newline="\n")
        draft.replace(path)
        if not written:
            written.append(path)
            say(f"writing {path}")

    with tempfile.TemporaryDirectory(prefix="sushi-report-") as work:
        Collector(
            suite, launcher=launcher or ProcessLauncher(), probe=probe or current_probe(),
            redactor=machine_redactor(suite.root), folder=Path(work),
            created=moment.isoformat(timespec="seconds"), say=say, save=save,
        ).collect(options)
    return written[0]


def _file_name(report: HardwareReport, moment: datetime) -> str:
    """Returns a file name made of the label, or else the first device, and the time."""
    name = report.label or report.devices[0].device.name
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "report"
    return f"{slug}-{moment:%Y%m%d-%H%M}{K_REPORT_SUFFIX}"
