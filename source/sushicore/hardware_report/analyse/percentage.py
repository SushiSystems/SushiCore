# percentage.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Writes a share as a percentage."""

from __future__ import annotations


def percentage(share: float) -> str:
    """Returns *share* in whole percent, or to one significant digit below one percent."""
    if share == 0.0 or abs(share) >= 0.01:
        return f"{share:.0%}"
    return f"{float(f'{share * 100.0:.1g}'):.9f}".rstrip("0").rstrip(".") + "%"
