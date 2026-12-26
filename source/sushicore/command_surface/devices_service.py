# devices_service.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""What ``devices`` hands to a CLI, and the protocol the CLI answers it with."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol, final


@final
@dataclass(frozen=True)
class DevicesRequest:
    """One ``devices`` the user asked for.

    Args:
        name: The device, or ``auto`` for every one; None to list them.
        setting: A level, ``main`` or ``auto``; None to list the devices the name fits.
        choose: Whether the user wants to set every level in one view.
        extra: The value of each parameter the CLI added, by name.
        obj: The object the Typer context carries, ``ctx.obj``; None when the CLI sets none.
    """

    name: str | None = None
    setting: str | None = None
    choose: bool = False
    extra: Mapping[str, object] = field(default_factory=dict)
    obj: object = None


class DevicesService(Protocol):
    """What lists and chooses the devices of this machine."""

    def devices(self, request: DevicesRequest) -> int:
        """Lists or chooses as *request* says and returns the exit code."""
        ...
