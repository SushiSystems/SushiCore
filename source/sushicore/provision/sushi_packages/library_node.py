# library_node.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""One library of a consumer chain, as the walk found it."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import final


@final
@dataclass(frozen=True, slots=True)
class LibraryNode:
    """A library's name, checkout, CLI, source exclusions, ABI mode and dependencies."""

    name: str
    checkout: Path
    #: The command in the checkout's ``cli/pyproject.toml``, empty when its fragment names none.
    cli: str
    package_exclude: tuple[str, ...]
    depends_on: tuple[str, ...]
    #: Consumer boundary ABI: ``"cpp"`` or ``"c"``.
    abi: str = "cpp"
    #: Whether the library builds with its own CLI toolchain instead of the consumer's compiler.
    own_toolchain: bool = False
    #: Whether the library or one below it compiles SYCL, so its package follows the toolchain.
    compiles_sycl: bool = False
    #: The environment variables whose value changes what the library's build makes.
    build_environment: tuple[str, ...] = ()
