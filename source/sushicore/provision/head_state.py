# head_state.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The outcome of asking git for a checkout's HEAD."""

from __future__ import annotations

import enum


class HeadState(enum.Enum):
    """The outcome of asking git for a checkout's HEAD."""

    READ = "read"
    UNTRUSTED = "untrusted"
    UNREADABLE = "unreadable"
