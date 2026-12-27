# scripted_programs.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Provides a suite and a launcher whose programs write what a test scripted."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path, PurePosixPath

from sushicore.hardware_report.collect.program_launcher import ProgramExit
from sushicore.hardware_report.collect.run_limits import RunLimits
from sushicore.hardware_report.collect.suite import BenchSuite, DeviceProgram, SuiteProgram
from sushicore.hardware_report.record.model import Machine, SuiteIdentity
from sushicore.hardware_report.record.result_stream import K_STREAM_VARIABLE
from sushicore.hardware_report.record.row_codec import measurement_to_json

from ..sample_report import row

K_HEADER = {"kind": "stream", "format": "sushi.bench_results", "format_version": 1, "program": "p",
            "project": "acme", "project_version": "1.0.0", "build": "release"}
K_MEASURED = {"kind": "measurement", **measurement_to_json(row())}
K_PEAK = {"kind": "characteristic", "name": "compute", "unit": "FLOP/s", "value": 1e9,
          "dtype": "FLOAT32", "size": None, "samples": []}


def device_line(index: int, name: str) -> dict:
    """Returns the line that lists a device pinned by the variable SELECTOR."""
    return {"kind": "device", "index": index, "name": name, "selection": {"SELECTOR": f"x:{index}"},
            "facts": {}}


def acme_suite(root: Path) -> BenchSuite:
    """Returns a suite of a device program and the benchmarks `level1` and `gemm`."""
    return BenchSuite(
        SuiteIdentity("acme", "1.0.0"), root,
        DeviceProgram(PurePosixPath("probe"), ("list",), ("before",), ("after",)),
        (SuiteProgram("level1", PurePosixPath("level1")), SuiteProgram("gemm", PurePosixPath("gemm"))),
        {"KEPT": "yes"})


class FixedProbe:
    """Reads the same machine every time."""

    def read(self) -> Machine:
        """Returns a machine with nothing in it but its system."""
        return Machine("Linux", "6.1")


class ScriptedLauncher:
    """Writes the scripted lines of the program that is run, and remembers the runs."""

    def __init__(self, scripts: Mapping[str, tuple[Sequence[dict], ProgramExit]]) -> None:
        """Keeps the lines and the end of each program, by its name and first argument."""
        self._scripts = scripts
        self.runs: list[tuple[str, str]] = []

    def run(self, command: Sequence[str], folder: Path, environment: Mapping[str, str],
            results: Path, limits: RunLimits) -> ProgramExit:
        """Plays the script of *command*."""
        name = " ".join((Path(command[0]).name, *command[1:]))
        self.runs.append((name, environment.get("SELECTOR", "")))
        lines, ended = self._scripts.get(name, ((), ProgramExit(0, 1.0)))
        if lines:
            text = "".join(json.dumps(line) + "\n" for line in (K_HEADER, *lines))
            Path(environment[K_STREAM_VARIABLE]).write_text(text, encoding="utf-8")
        return ended
