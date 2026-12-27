# keep_going.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Names what a build program takes to go on after a step fails."""

from __future__ import annotations

from typing import Mapping

#: The arguments of each generator's build program; Ninja counts the failures it stands, 0 for all.
_K_ARGUMENTS: Mapping[str, tuple[str, ...]] = {
    "Ninja": ("-k", "0"),
    "Ninja Multi-Config": ("-k", "0"),
    "Unix Makefiles": ("-k",),
}


def keep_going_arguments(generator: str | None) -> tuple[str, ...]:
    """Returns the arguments with which *generator*'s build program runs every step it still can.

    None, the generator of a tree without a cache, and a generator with no such argument give an
    empty tuple.
    """
    return _K_ARGUMENTS.get(generator or "", ())
