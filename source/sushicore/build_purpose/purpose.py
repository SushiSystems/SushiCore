# purpose.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Names what a build is made for: the machine it runs on, or any machine."""

from __future__ import annotations

import enum


class Purpose(str, enum.Enum):
    """Where the programs and libraries of a build run."""

    #: Runs on the machine that builds it, so it is built for that machine alone.
    THIS_MACHINE = "this-machine"

    #: Is given away, so the same sources make the same thing wherever it is built.
    ANY_MACHINE = "any-machine"
