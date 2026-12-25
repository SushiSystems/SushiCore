# toolchain_choice.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The SYCL toolchain a build chose, as the packages below it need to know it."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, final


@final
@dataclass(frozen=True, slots=True)
class ToolchainChoice:
    """One chosen toolchain.

    Args:
        name: The value of the ``toolchain`` setting.
        compiler: The C++ compiler it builds with.
        identity: What tells two installs of it apart beyond the compiler, or ''.
        settings: The settings that name its files, by field, handed to a nested build.
    """

    name: str
    compiler: str
    identity: str = ""
    settings: Mapping[str, str] = field(default_factory=dict)
