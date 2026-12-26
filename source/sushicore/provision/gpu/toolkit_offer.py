# toolkit_offer.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Defines what a backend offers to install for the GPUs of its maker."""

from __future__ import annotations

import dataclasses
import typing


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class ToolkitOffer:
    """The toolkit a setup installs for one maker.

    Args:
        name: Its name in a sentence, such as ``ROCm``.
        platforms: The platforms whose kernels need it; on any other the GPU driver is enough.
        cost: What installing it takes, such as ``a download of about 5 GB``; empty when little.
    """

    name: str
    platforms: tuple[str, ...]
    cost: str = ""
