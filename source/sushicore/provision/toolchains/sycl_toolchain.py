# sycl_toolchain.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Declares what a build asks of a SYCL toolchain; the package building holds one class for each."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, final, runtime_checkable

from .toolchain_search import ToolchainSearch


@final
@dataclass(frozen=True, slots=True)
class SearchFolders:
    """Holds the folders a toolchain needs on the search paths of a build and of a run."""

    programs: tuple[str, ...] = ()
    libraries: tuple[str, ...] = ()


@final
@dataclass(frozen=True, slots=True)
class EnvironmentScript:
    """Holds the shell script that sets a toolchain's environment on Linux, and its arguments."""

    path: Path
    arguments: tuple[str, ...] = ()


@runtime_checkable
class SyclToolchain(Protocol):
    """Answers what a build, a run and the toolchain command ask about one SYCL toolchain.

    Attributes:
        name: The value of the ``toolchain`` setting that selects it.
        description: The line the toolchain command and ``setup`` print about it.
        compilers: The names of its C and C++ compiler, for settings that pin none.
        missing_compiler: The sentence that says which compiler is not installed.
        install_note: What a person should know before installing it, or ''.
        uses_llvm_bundle: Whether the intel/llvm bundle's clang++ compiles the host code.
    """

    name: str
    description: str
    compilers: tuple[str, str]
    missing_compiler: str
    install_note: str
    uses_llvm_bundle: bool

    def program(self, search: ToolchainSearch) -> str:
        """Return the path of its installed SYCL compiler, or ''."""
        ...

    def compiler(self, search: ToolchainSearch) -> str:
        """Return the C++ compiler CMake is given, a bare name when none is found."""
        ...

    def is_installed(self, search: ToolchainSearch) -> bool:
        """Tell whether every file a build needs of it is there."""
        ...

    def install_advice(self, program: str) -> str:
        """Return what installs it: a command of the CLI *program*, or the setting that names one."""
        ...

    def search_folders(self, search: ToolchainSearch) -> SearchFolders:
        """Return the folders its compiler and its run-time libraries are found in."""
        ...

    def environment_script(self, search: ToolchainSearch) -> EnvironmentScript | None:
        """Return the script a Linux build sources first, or None when it needs none."""
        ...

    def sanitizer_flags(self, search: ToolchainSearch) -> str:
        """Return the AddressSanitizer flags its C++ compiler takes."""
        ...

    def sanitizer_substitutes(self, search: ToolchainSearch) -> tuple[tuple[str, str], ...]:
        """Return the C and C++ compilers a sanitizer build takes before its own, best first."""
        ...

    def definitions(self, search: ToolchainSearch) -> tuple[str, ...]:
        """Return the ``-D`` arguments this toolchain alone gives CMake."""
        ...

    def settings(self, search: ToolchainSearch) -> dict[str, str]:
        """Return the settings that name the files found of it, by field."""
        ...

    def identity(self, search: ToolchainSearch) -> str:
        """Return what tells two installs of it apart beyond the C++ compiler, or ''."""
        ...


def setup_command(program: str, name: str) -> str:
    """Return the command of the CLI *program* that installs the toolchain *name*."""
    return f"{program} setup --toolchain {name}"
