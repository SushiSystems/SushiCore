# registry.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The one table of SYCL toolchains: a row pairs what installs one with what builds with it."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import final

from ...errors import ConfigError
from ..config import K_DEFAULT_TOOLCHAIN
from .adaptivecpp import ADAPTIVECPP
from .building.adaptive_cpp import AdaptiveCppBuilding
from .building.intel_llvm import IntelLlvmBuilding
from .building.one_api import OneApiBuilding
from .building.sushi_sycl import SushiSyclBuilding
from .intel_llvm import INTEL_LLVM
from .oneapi import ONEAPI
from .sushisycl import SUSHISYCL
from .sycl_toolchain import SyclToolchain
from .toolchain import Toolchain


class ToolchainTableError(ConfigError):
    """Reports a table with no row, two rows of one name, or a row of two toolchains."""


class UnknownToolchainError(ConfigError):
    """Reports a toolchain name that no row of the table carries."""


@final
@dataclass(frozen=True, slots=True)
class ToolchainRow:
    """One SYCL toolchain: what ``setup`` asks of it and what a build does."""

    installer: Toolchain
    building: SyclToolchain

    @property
    def name(self) -> str:
        """Return the name both halves carry."""
        return self.building.name


@final
class ToolchainRegistry:
    """The SYCL toolchains in the order they are listed and installed.

    A compiler two toolchains share belongs to the first of them.

    Args:
        rows: The toolchains.
        default: The name of the toolchain of a build that names none; the first row when omitted.

    Raises:
        ToolchainTableError: There is no row, two rows share a name, the halves of a row differ, or
            no row has the name *default*.
    """

    def __init__(self, rows: tuple[ToolchainRow, ...], default: str = "") -> None:
        """Validate and store *rows*, indexing them by name."""
        if not rows:
            raise ToolchainTableError("A table of toolchains holds at least one.")
        by_name: dict[str, ToolchainRow] = {}
        for row in rows:
            if row.installer.key != row.building.name:
                raise ToolchainTableError(f"One row names the toolchains '{row.installer.key}' "
                                          f"and '{row.building.name}'.")
            if row.name in by_name:
                raise ToolchainTableError(f"Two rows name the toolchain '{row.name}'.")
            by_name[row.name] = row
        if default and default not in by_name:
            raise ToolchainTableError(f"No row names the default toolchain '{default}'.")
        self._default = by_name[default or rows[0].name]
        self._rows = tuple(rows)
        self._by_name = by_name

    def rows(self) -> tuple[ToolchainRow, ...]:
        """Return every row, in order."""
        return self._rows

    def names(self) -> tuple[str, ...]:
        """Return the name of every toolchain, in order."""
        return tuple(self._by_name)

    @property
    def default(self) -> SyclToolchain:
        """Return the toolchain of a build that names none."""
        return self._default.building

    def row(self, name: str) -> ToolchainRow:
        """Return the row of *name*.

        Raises:
            UnknownToolchainError: No row has that name; the message lists the names there are.
        """
        found = self._by_name.get(name)
        if found is None:
            raise UnknownToolchainError(
                f"Unknown toolchain '{name}'; choose one of: {', '.join(self.names())}.")
        return found

    def building(self, name: str) -> SyclToolchain:
        """Return what a build asks of the toolchain *name*; raises as :meth:`row` does."""
        return self.row(name).building

    def of_compiler(self, compiler: str, chosen: SyclToolchain) -> SyclToolchain:
        """Return the toolchain whose C++ compiler *compiler* is; *chosen* when it is, or none is."""
        name = Path(compiler).stem
        return next((toolchain for toolchain in (chosen, *(row.building for row in self._rows))
                     if toolchain.compilers[1] == name), chosen)


DEFAULT_REGISTRY = ToolchainRegistry((
    ToolchainRow(INTEL_LLVM, IntelLlvmBuilding()),
    ToolchainRow(ADAPTIVECPP, AdaptiveCppBuilding()),
    ToolchainRow(ONEAPI, OneApiBuilding()),
    ToolchainRow(SUSHISYCL, SushiSyclBuilding()),
), default=K_DEFAULT_TOOLCHAIN)
