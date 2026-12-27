# opencl_processors.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads the processors the machine's OpenCL drivers report, through a program of its own."""

from __future__ import annotations

import dataclasses
import json
import logging
import sys
import typing

from ..proc import CommandRunner
from ..quiet_runner import quiet_runner
from .gpu.opencl_library import K_QUERY_TIMEOUT

_log = logging.getLogger(__name__)

#: The module that lists the processors when run as a program.
K_PROGRAM = "sushicore.provision.opencl_processor_program"


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class OpenClProcessor:
    """The processor as one OpenCL driver describes it.

    Args:
        name: The device name.
        driver: The name of the driver's platform, such as ``Intel(R) OpenCL``.
        version: The version of the driver, empty when it gives none.
    """

    name: str
    driver: str
    version: str = ""


def parse_processors(text: str) -> tuple[OpenClProcessor, ...]:
    """Return the processors *text* lists, one JSON object per line; other lines are left out."""
    processors = []
    for line in text.splitlines():
        if not line.startswith("{"):
            continue
        try:
            entry = json.loads(line)
            processors.append(OpenClProcessor(str(entry["name"]), str(entry["driver"]),
                                              str(entry.get("version", ""))))
        except (ValueError, KeyError, TypeError) as error:
            _log.info("an OpenCL processor line could not be read (%s): %s", error, line)
    return tuple(processors)


def read_opencl_processors(runner: CommandRunner | None = None) -> tuple[OpenClProcessor, ...]:
    """Return the processor once per OpenCL driver that runs on it; empty without one.

    Args:
        runner: Runs the program; the quiet runner when ``None``.
    """
    command = [sys.executable, "-m", K_PROGRAM]
    code, out, err = (runner or quiet_runner()).capture(command, timeout=K_QUERY_TIMEOUT)
    if code != 0:
        _log.info("the OpenCL drivers did not answer to the end (exit %d: %s)", code, err.strip())
    return parse_processors(out)
