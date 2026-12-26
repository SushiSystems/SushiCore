# toolchain_part.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The interface of a part a vendor's device code needs inside the compiler's own folder."""

from __future__ import annotations

import typing
from pathlib import Path


@typing.runtime_checkable
class ToolchainPart(typing.Protocol):
    """Installs one such part into a toolchain tree and recognises it there."""

    @property
    def name(self) -> str:
        """Return the part's name for console lines."""
        ...

    def is_installed(self, toolchain_root: Path) -> bool:
        """Report whether the tree at *toolchain_root* holds the part."""
        ...

    def install(self, toolchain_root: Path) -> None:
        """Install the part into the tree at *toolchain_root*, whole or not at all.

        Raises:
            ToolkitSourceError: The part could not be found, downloaded, verified or unpacked.
        """
        ...
