# toolchain_part_memory.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""An in-memory :class:`ToolchainPart` for tests."""

from __future__ import annotations

import typing
from pathlib import Path


@typing.final
class InMemoryToolchainPart:
    """Remembers the trees it was installed into and writes nothing.

    Args:
        name: The part's name.
        fail_with: Raised by ``install`` in place of installing; ``None`` raises nothing.
    """

    def __init__(self, name: str = "part", *, fail_with: Exception | None = None) -> None:
        """Start installed nowhere."""
        self._name = name
        self._fail_with = fail_with
        self.installed: list[Path] = []

    @property
    def name(self) -> str:
        """Return the part's name."""
        return self._name

    def is_installed(self, toolchain_root: Path) -> bool:
        """Report whether ``install`` ran for *toolchain_root*."""
        return toolchain_root in self.installed

    def install(self, toolchain_root: Path) -> None:
        """Remember *toolchain_root*, or raise the configured error."""
        if self._fail_with is not None:
            raise self._fail_with
        self.installed.append(toolchain_root)
