# target_architecture.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Names an architecture to compile for that no device of the machine has."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import final

#: The maker of each family of architectures, with the form of their names.
K_FAMILIES = (
    ("nvidia", re.compile(r"sm_\d+[a-z]?")),
    ("amd", re.compile(r"gfx[0-9a-f]+")),
)


@final
@dataclass(frozen=True, slots=True)
class TargetArchitecture:
    """One architecture kernels are compiled for."""

    maker: str
    name: str


def target_named(word: str) -> TargetArchitecture | None:
    """Return the architecture *word* spells, such as ``gfx1200``, or None for any other word."""
    name = word.strip().lower()
    for maker, form in K_FAMILIES:
        if form.fullmatch(name):
            return TargetArchitecture(maker, name)
    return None
