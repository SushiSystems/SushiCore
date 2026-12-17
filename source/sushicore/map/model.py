# model.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Holds the modules, files and dependency edges read from one repository."""

from __future__ import annotations

import enum
from dataclasses import dataclass, field


K_CODE_SUFFIXES = frozenset(
    {".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx", ".inl", ".ipp", ".cu", ".cuh",
     ".m", ".mm", ".glsl", ".comp", ".vert", ".frag"}
)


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
    """Describes one dependency a CMake file declares between two module directories.

    `direct` is False for a module a named target only brings along. `headers_only` is True for
    a dependency taken to compile against, with nothing linked.
    """

    source: str
    target: str
    public: bool
    where: Location
    direct: bool = True
    headers_only: bool = False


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
    #: Per module directory, the outside packages it links publicly.
    packages: dict[str, frozenset[str]] = field(default_factory=dict)
    #: Per file, the folders it includes from that no file of the repository answers.
    outside: dict[str, frozenset[str]] = field(default_factory=dict)
