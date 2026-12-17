# model.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Holds the modules, files and dependency edges read from one repository."""

from __future__ import annotations

import enum
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class Location:
    """Points at one line of one file of the repository."""

    path: str
    line: int

    def __str__(self) -> str:
        """Returns the location as `path:line`."""
        return f"{self.path}:{self.line}"


class ModuleKind(enum.Enum):
    """Names what the targets of a module directory produce."""

    LIBRARY = "library"  #: At least one target other code links.
    PROGRAM = "program"  #: Executables and nothing linkable.
    TEST = "test"  #: Test targets only.


@dataclass(frozen=True, slots=True)
class Module:
    """Describes one directory whose CMakeLists.txt declares at least one target."""

    directory: str
    name: str
    kind: ModuleKind
    targets: tuple[str, ...]
    declared_at: Location


@dataclass(frozen=True, slots=True)
class Link:
    """Describes one dependency a CMake file declares between two module directories."""

    source: str
    target: str
    public: bool
    where: Location


@dataclass(frozen=True, slots=True)
class Include:
    """Describes one `#include` that resolves to a file of the repository."""

    source: str
    target: str
    line: int


@dataclass(frozen=True, slots=True)
class RepositoryMap:
    """Holds everything read from one repository; paths are relative and use `/`."""

    name: str
    files: tuple[str, ...]
    modules: dict[str, Module]
    owners: dict[str, str]
    links: tuple[Link, ...]
    includes: tuple[Include, ...]
    briefs: dict[str, str] = field(default_factory=dict)
    documents: dict[str, str] = field(default_factory=dict)
