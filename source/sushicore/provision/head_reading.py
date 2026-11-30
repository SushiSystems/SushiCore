# head_reading.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""What git answered when asked for a checkout's HEAD."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from .head_state import HeadState


@final
@dataclass(frozen=True, slots=True)
class HeadReading:
    """What git answered when asked for a checkout's HEAD.

    Args:
        commit: The lower-case commit, empty unless *state* is ``READ``.
        message: The first line git printed when it failed, empty when it read the commit.
    """

    state: HeadState
    commit: str = ""
    message: str = ""
