# library_finder.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the shared libraries a set of programs needs beside the ones every system has."""

from __future__ import annotations

import os
import re
import subprocess
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Protocol, final

from ..errors import KitError
from .portable_executable import imported_libraries

#: Libraries of the Visual C++ runtime: Windows does not carry them, and a program may bring its own.
K_COMPILER_RUNTIME = re.compile(r"^(vcruntime|msvcp|concrt|vcomp)\d+.*\.dll$", re.IGNORECASE)
#: Libraries of the machine that runs: the C library, the C++ runtime its drivers use, NVIDIA's driver.
K_LINUX_SYSTEM = re.compile(
    r"^(ld-linux.*|linux-vdso|libc|libm|libdl|librt|libpthread|libresolv|libutil|libstdc\+\+|"
    r"libgcc_s|libcuda|libnvidia-.*)\.so")
K_LDD_LINE = re.compile(r"^\s*(\S+) => (not found|\S+)")


class LibraryFinder(Protocol):
    """Finds the libraries to pack with programs."""

    def find(self, programs: Sequence[Path], environment: Mapping[str, str]) -> list[Path]:
        """Returns the libraries *programs* load under *environment*, each once, sorted by name."""
        ...


@final
class WindowsLibraryFinder:
    """Follows the import tables, and looks each name up as Windows would: beside, then on PATH."""

    def __init__(self, system: Path | None = None) -> None:
        """Keeps the folder of the libraries Windows carries; this machine's by default."""
        self._system = system or Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"

    def find(self, programs: Sequence[Path], environment: Mapping[str, str]) -> list[Path]:
        """Returns the libraries *programs* load under *environment*, each once, sorted by name.

        Raises:
            KitError: A library is in no folder that is looked in.
        """
        search = next((value for name, value in environment.items() if name.upper() == "PATH"), "")
        path = [Path(folder) for folder in search.split(os.pathsep) if folder]
        found: dict[str, Path] = {}
        waiting = list(programs)
        while waiting:
            image = waiting.pop()
            for name in imported_libraries(image.read_bytes()):
                key = name.lower()
                if key in found or self._is_system(name):
                    continue
                folders = [image.parent, *path, self._system]
                place = next((folder / name for folder in folders if (folder / name).is_file()), None)
                if place is None:
                    raise KitError(f"{image.name} needs {name}, which is in no folder on PATH")
                found[key] = place
                waiting.append(place)
        return [found[key] for key in sorted(found)]

    def _is_system(self, name: str) -> bool:
        """Returns whether every Windows carries the library."""
        if name.lower().startswith(("api-ms-", "ext-ms-")):
            return True
        return not K_COMPILER_RUNTIME.match(name) and (self._system / name).is_file()


@final
class LinuxLibraryFinder:
    """Asks the loader itself, through `ldd`, what it would load."""

    def __init__(self, ldd: Callable[[Path, Mapping[str, str]], str] | None = None) -> None:
        """Keeps what runs `ldd` on a program and returns what it printed."""
        self._ldd = ldd or _run_ldd

    def find(self, programs: Sequence[Path], environment: Mapping[str, str]) -> list[Path]:
        """Returns the libraries *programs* load under *environment*, each once, sorted by name.

        Raises:
            KitError: The loader does not find a library.
        """
        found: dict[str, Path] = {}
        for program in programs:
            for line in self._ldd(program, environment).splitlines():
                match = K_LDD_LINE.match(line)
                if match is None or K_LINUX_SYSTEM.match(match[1]):
                    continue
                if match[2] == "not found":
                    raise KitError(f"{program.name} needs {match[1]}, which is not found")
                found[match[1]] = Path(match[2])
        return [found[name] for name in sorted(found)]


def current_finder() -> LibraryFinder:
    """Returns the finder of the running operating system."""
    return WindowsLibraryFinder() if os.name == "nt" else LinuxLibraryFinder()


def _run_ldd(program: Path, environment: Mapping[str, str]) -> str:
    """Returns what `ldd` prints about *program*."""
    try:
        done = subprocess.run(["ldd", str(program)], env=dict(environment), capture_output=True,
                              text=True, check=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as error:
        raise KitError(f"ldd could not read {program.name}: {error}") from error
    return done.stdout
