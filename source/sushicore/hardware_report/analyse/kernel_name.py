# kernel_name.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Names a kernel of a report, so that two programs may time operations of one name."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final


@final
@dataclass(frozen=True, slots=True)
class KernelName:
    """Names the rows of one kernel at every size: its program, its operation and its type."""

    program: str
    operation: str
    dtype: str

    def __str__(self) -> str:
        """Returns the name as the views print it."""
        return f"{self.operation} {self.dtype} ({self.program})"
