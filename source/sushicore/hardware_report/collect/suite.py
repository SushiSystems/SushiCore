# suite.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Describes the benchmark programs a report is made with, and reads and writes that description."""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, final

from ..errors import SuiteError
from ..record.json_fields import JsonFields
from ..record.model import SuiteIdentity

K_SUITE_FORMAT = "sushi.bench_suite"
K_SUITE_VERSION = 1
K_SUITE_KEYS = ("format", "format_version", "project", "version", "revision", "device_program",
                "programs", "library_folder")
K_DEVICE_PROGRAM_KEYS = ("path", "list_arguments", "before_arguments", "after_arguments")
K_PROGRAM_KEYS = ("name", "path", "arguments")


@final
@dataclass(frozen=True, slots=True)
class DeviceProgram:
    """Names the program that lists the devices and measures what each can do.

    `list_arguments` make it write one device line for each device, `before_arguments` every
    characteristic of its first device, and `after_arguments` the few that show a device that slowed.
    """

    path: PurePosixPath
    list_arguments: tuple[str, ...]
    before_arguments: tuple[str, ...]
    after_arguments: tuple[str, ...]


@final
@dataclass(frozen=True, slots=True)
class SuiteProgram:
    """Names one benchmark program, its path below the suite's root and its arguments."""

    name: str
    path: PurePosixPath
    arguments: tuple[str, ...] = ()


@final
@dataclass(frozen=True, slots=True)
class BenchSuite:
    """Holds the programs of a suite, the folder their paths start at and the environment they need."""

    identity: SuiteIdentity
    root: Path
    device_program: DeviceProgram
    programs: tuple[SuiteProgram, ...]
    environment: Mapping[str, str]


def suite_to_json(suite: BenchSuite, library_folder: str) -> str:
    """Returns the text of a suite file.

    Args:
        suite: The programs, their paths below the root the file is put in.
        library_folder: Where their libraries are, below that root.
    """
    program = suite.device_program
    return json.dumps({
        "format": K_SUITE_FORMAT,
        "format_version": K_SUITE_VERSION,
        "project": suite.identity.project,
        "version": suite.identity.version,
        "revision": suite.identity.revision,
        "device_program": {
            "path": str(program.path),
            "list_arguments": list(program.list_arguments),
            "before_arguments": list(program.before_arguments),
            "after_arguments": list(program.after_arguments),
        },
        "programs": [{"name": p.name, "path": str(p.path), "arguments": list(p.arguments)}
                     for p in suite.programs],
        "library_folder": library_folder,
    }, indent=1) + "\n"


def suite_from_json(text: str, root: Path, environment: Mapping[str, str]) -> BenchSuite:
    """Returns the suite a file's *text* describes.

    Its libraries are put first in *environment*.

    Raises:
        ReportFormatError: A member of the file is missing or mistyped.
        SuiteError: The file is no suite, or is of an unknown version.
    """
    try:
        document: Any = json.loads(text)
    except ValueError as error:
        raise SuiteError(f"the suite file is not JSON: {error}") from error
    if not isinstance(document, dict) or document.get("format") != K_SUITE_FORMAT:
        raise SuiteError(f"not a suite file: 'format' is not '{K_SUITE_FORMAT}'")
    if document.get("format_version") != K_SUITE_VERSION:
        raise SuiteError(f"the suite is version {document.get('format_version')}, "
                         f"and this collector reads {K_SUITE_VERSION}")
    fields = JsonFields(document, "suite", K_SUITE_KEYS)
    device = fields.child("device_program", K_DEVICE_PROGRAM_KEYS)
    return BenchSuite(
        identity=SuiteIdentity(fields.text("project"), fields.text("version"),
                               fields.text("revision")),
        root=root,
        device_program=DeviceProgram(
            PurePosixPath(device.text("path")), device.texts("list_arguments"),
            device.texts("before_arguments"), device.texts("after_arguments")),
        programs=tuple(
            SuiteProgram(p.text("name"), PurePosixPath(p.text("path")), p.texts("arguments"))
            for p in fields.children("programs", K_PROGRAM_KEYS)),
        environment=with_libraries(environment, root / fields.text("library_folder")),
    )


def with_libraries(environment: Mapping[str, str], folder: Path) -> dict[str, str]:
    """Returns *environment* with *folder* first where the system looks for shared libraries."""
    variable = "PATH" if os.name == "nt" else "LD_LIBRARY_PATH"
    found = {name.upper() if os.name == "nt" else name: value
             for name, value in environment.items()}
    found[variable] = os.pathsep.join(filter(None, (str(folder), found.get(variable))))
    return found
