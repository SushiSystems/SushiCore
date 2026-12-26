# maker_toolkit.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Defines what compiling kernels for one maker's GPUs needs on a machine."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import final


@final
@dataclass(frozen=True, slots=True)
class MakerToolkit:
    """The toolkit of one maker, installed or not.

    Args:
        name: Its name in a sentence, such as ``ROCm``.
        folder: Where one is that serves the GPUs; None while one has to be installed.
        cost: What installing it takes, such as ``a download of about 5 GB``; empty when little.
        is_ours: Whether a Sushi setup installed it, so that the folder holds nothing else.
        unfit_folder: Where one is that is not used for the GPUs; None when there is none.
    """

    name: str
    folder: Path | None = None
    cost: str = ""
    is_ours: bool = False
    unfit_folder: Path | None = None
