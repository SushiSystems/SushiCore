# rocm_selection.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Chooses the ROCm tarball of a machine: the newest release of a family that covers its AMD cards.

A machine whose cards no family covers together gets the one of its strongest card.
"""

from __future__ import annotations

import typing

from .amd_hardware import AmdHardware
from .rocm_package import RocmPackage


def select_package(hardware: AmdHardware,
                   packages: typing.Iterable[RocmPackage]) -> RocmPackage | None:
    """Return the tarball that covers the most cards from the strongest on, or None without one.

    Of the families that cover them the newest release wins, then the leanest family.
    """
    published = tuple(packages)
    for count in range(len(hardware.targets), 0, -1):
        fitting = [p for p in published if all(p.builds_for(t) for t in hardware.targets[:count])]
        if fitting:
            return max(fitting, key=lambda p: (p.version, p.specificity(), p.family == p.pattern,
                                               p.family.endswith("-all"), p.family))
    return None
