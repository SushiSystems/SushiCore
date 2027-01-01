# result_stream.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads the lines a benchmark program writes while it runs, one JSON object each.

The format is in docs/reference/HARDWARE_REPORT.md.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, final

from ..errors import ReportFormatError
from .json_fields import JSONFields
from .model import Characteristic, Device, Measurement, RowName, Skip
from .row_codec import (
    K_CHARACTERISTIC_KEYS, K_DEVICE_KEYS, K_MEASUREMENT_KEYS, K_ROW_NAME_KEYS, K_SKIP_KEYS,
    characteristic_from_json, device_from_json, measurement_from_json, row_name_from_json,
    skip_from_json,
)

#: The variable that names the file a benchmark program writes its results to.
K_STREAM_VARIABLE = "SUSHI_BENCH_RESULTS"
K_STREAM_FORMAT = "sushi.bench_results"
K_STREAM_VERSION = 2

#: Every version read; version 1 states no `full_speed` of a row.
K_READ_STREAM_VERSIONS = (1, K_STREAM_VERSION)
K_HEADER_KEYS = ("format", "format_version", "program", "project", "project_version", "build")


@final
@dataclass(frozen=True, slots=True)
class ResultStream:
    """Holds what one program wrote; `unfinished` is a row that began and never got its line.

    `problems` holds one text for each line that could not be read.
    """

    build: str = ""
    devices: tuple[Device, ...] = ()
    characteristics: tuple[Characteristic, ...] = ()
    measurements: tuple[Measurement, ...] = ()
    skips: tuple[Skip, ...] = ()
    errors: tuple[str, ...] = ()
    problems: tuple[str, ...] = ()
    unfinished: RowName | None = None
    ended: bool = False


@final
class ResultStreamReader:
    """Reads one stream; a line cut short by a crash costs that line and nothing before it."""

    def __init__(self) -> None:
        """Starts with an empty stream."""
        self._build = ""
        self._devices: list[Device] = []
        self._characteristics: list[Characteristic] = []
        self._measurements: list[Measurement] = []
        self._skips: list[Skip] = []
        self._errors: list[str] = []
        self._problems: list[str] = []
        self._running: RowName | None = None
        self._ended = False
        self._kinds: dict[str, tuple[tuple[str, ...], Callable[[JSONFields], None]]] = {
            "stream": (K_HEADER_KEYS, self._header),
            "device": (K_DEVICE_KEYS, lambda f: self._devices.append(device_from_json(f))),
            "characteristic": (
                K_CHARACTERISTIC_KEYS,
                lambda f: self._characteristics.append(characteristic_from_json(f))),
            "begin": (K_ROW_NAME_KEYS, self._begin),
            "measurement": (K_MEASUREMENT_KEYS, self._measurement),
            "skip": (K_SKIP_KEYS, lambda f: self._skips.append(skip_from_json(f))),
            "error": (("message",), lambda f: self._errors.append(f.text("message"))),
            "end": ((), self._end),
        }

    def read(self, text: str) -> ResultStream:
        """Returns what the lines of *text* hold.

        Raises:
            ReportFormatError: The first line does not open a stream of a known version.
        """
        lines = [line for line in text.splitlines() if line.strip()]
        for number, line in enumerate(lines, start=1):
            try:
                self._line(line)
            except (ValueError, ReportFormatError) as error:
                if number == 1:
                    raise ReportFormatError(f"not a result stream: {error}") from error
                self._problems.append(f"line {number}: {error}")
        return ResultStream(
            self._build, tuple(self._devices), tuple(self._characteristics),
            tuple(self._measurements), tuple(self._skips), tuple(self._errors),
            tuple(self._problems), self._running, self._ended,
        )

    def _line(self, line: str) -> None:
        """Takes one line in."""
        value: Any = json.loads(line)
        if not isinstance(value, dict):
            raise ReportFormatError("not an object")
        kind = value.pop("kind", None)
        if kind not in self._kinds:
            raise ReportFormatError(f"unknown kind '{kind}'")
        keys, take = self._kinds[kind]
        take(JSONFields(value, str(kind), keys))

    def _header(self, fields: JSONFields) -> None:
        """Checks the format and its version."""
        named = fields.text("format")
        if named != K_STREAM_FORMAT:
            raise ReportFormatError(f"the format is '{named}', not '{K_STREAM_FORMAT}'")
        version = fields.whole("format_version")
        if version not in K_READ_STREAM_VERSIONS:
            raise ReportFormatError(
                f"the stream is version {version}, and this reader reads up to {K_STREAM_VERSION}")
        self._build = fields.text("build")

    def _begin(self, fields: JSONFields) -> None:
        """Keeps the row that is running."""
        self._running = row_name_from_json(fields)

    def _measurement(self, fields: JSONFields) -> None:
        """Keeps a finished row; none is running after it."""
        self._measurements.append(measurement_from_json(fields))
        self._running = None

    def _end(self, fields: JSONFields) -> None:
        """Notes that the program reached its end."""
        self._ended = True
        self._running = None
