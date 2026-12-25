# toolchain_service.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""What ``toolchain`` hands to a CLI, and the protocol the CLI answers it with."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Optional, Protocol, final


@final
@dataclass(frozen=True)
class ToolchainRequest:
    """One ``toolchain`` the user asked for.

    Args:
        name: The toolchain to choose, or None to list them.
        extra: The value of each parameter the CLI added, by name.
        obj: The object the Typer context carries, ``ctx.obj``; None when the CLI sets none.
    """

    name: Optional[str] = None
    extra: Mapping[str, object] = field(default_factory=dict)
    obj: object = None


class ToolchainService(Protocol):
    """What lists and chooses the SYCL toolchain of a CLI's builds."""

    def toolchain(self, request: ToolchainRequest) -> int:
        """Lists or chooses as *request* says and returns the exit code."""
