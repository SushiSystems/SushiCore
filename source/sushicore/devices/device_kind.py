# device_kind.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Defines the kinds of devices a kernel runs on."""

from __future__ import annotations

from enum import Enum
from typing import final


@final
class DeviceKind(Enum):
    """Where a device sits in the machine; the value is its word in files and commands."""

    CARD = "card"
    INTEGRATED = "integrated"
    PROCESSOR = "cpu"

    @property
    def is_gpu(self) -> bool:
        """Whether the device is a GPU, on a card or inside the processor."""
        return self is not DeviceKind.PROCESSOR
