# kit_main.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Runs the collection of a kit: the unpacked folder a person without this package starts."""

from __future__ import annotations

import argparse
import os
from collections.abc import Sequence
from pathlib import Path

from ..errors import HardwareReportError
from .collector import CollectOptions
from .run_limits import K_DEFAULT_SILENCE, K_DEFAULT_TIMEOUT, RunLimits
from .session import collect_to_file
from .suite import BenchSuite, suite_from_json

#: The suite file of a kit, at its top.
K_KIT_SUITE = "suite.json"


def main(kit: Path, arguments: Sequence[str] | None = None) -> int:
    """Runs the suite unpacked at *kit* and returns the exit code.

    Returns:
        0 for a written report, 1 for a collection that could not start and 130 for one a person
        stopped; the file of a stopped one holds what it reached.
    """
    parser = argparse.ArgumentParser(
        description="Run the benchmarks on every device of this machine and write one report file. "
                    "Nothing is sent anywhere.")
    parser.add_argument("--label", default="", help="A name for this machine, written in the report.")
    parser.add_argument("--only", action="append", default=[], metavar="PROGRAM",
                        help="Run this program alone; repeat it for more.")
    parser.add_argument("--device", action="append", default=[], type=int, metavar="INDEX",
                        help="Measure this device alone; repeat it for more.")
    parser.add_argument("--timeout", type=float, default=K_DEFAULT_TIMEOUT, metavar="SECONDS",
                        help="How long one program may run.")
    parser.add_argument("--silence", type=float, default=K_DEFAULT_SILENCE, metavar="SECONDS",
                        help="How long one program may run without a new result.")
    chosen = parser.parse_args(arguments)
    options = CollectOptions(chosen.label, tuple(chosen.only), tuple(chosen.device),
                             RunLimits(chosen.timeout, chosen.silence))
    try:
        suite = suite_from_json((kit / K_KIT_SUITE).read_text(encoding="utf-8"), kit, os.environ)
        _allow_to_run(suite)
        path = collect_to_file(suite, kit, options, lambda line: print(line, flush=True))
    except (HardwareReportError, OSError) as error:
        print(f"The report could not be made: {error}")
        return 1
    except KeyboardInterrupt:
        print("Stopped. The report file holds every program that had finished.")
        return 130
    print(f"\nDone. Send this file back:\n  {path}")
    return 0


def _allow_to_run(suite: BenchSuite) -> None:
    """Marks the programs of *suite* as executable, a mark some tools drop when they unpack a zip."""
    for path in (suite.device_program.path, *(program.path for program in suite.programs)):
        program = suite.root / path
        if program.is_file() and not os.access(program, os.X_OK):
            program.chmod(program.stat().st_mode | 0o755)
