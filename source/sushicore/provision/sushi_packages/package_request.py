# package_request.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""What a consumer asks the package resolver for."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Collection, Mapping, final

from ..closure import DEFAULT_FRAGMENT
from .toolchain_choice import ToolchainChoice


def no_gpus() -> str:
    """Return the empty text of a build that compiles for no GPU of the machine."""
    return ""


@final
@dataclass(frozen=True, slots=True)
class PackageRequest:
    """The consumer, its compiler and its build type, and the choices it makes per library.

    Args:
        owner: The consumer's lower-case name.
        root: The consumer's checkout.
        compiler: The SYCL compiler the consumer builds with.
        build_type: The consumer's build type; lower-cased into the key.
        libraries: The libraries to resolve, with what each depends on; None resolves all.
        toolchain: The SYCL toolchain of the whole build; None when the consumer chooses none.
        gpus: Names the GPU architectures the build compiles for; asked for a SYCL library alone.
    """

    owner: str
    root: Path
    compiler: str
    build_type: str
    options: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    configured: Mapping[str, str] = field(default_factory=dict)
    fragment: str = DEFAULT_FRAGMENT
    vcpkg_root: Path | None = None
    triplet: str = ""
    libraries: Collection[str] | None = None
    toolchain: ToolchainChoice | None = None
    gpus: Callable[[], str] = no_gpus
