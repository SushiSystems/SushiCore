# device_toolkits_memory.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Implements the toolkits of a machine from fixed values, for tests."""

from __future__ import annotations

from collections.abc import Sequence
from typing import final

from .maker_toolkit import MakerToolkit


@final
class InMemoryDeviceToolkits:
    """Answers from the toolkits it was given.

    Args:
        toolkits: The toolkit of each maker, by the maker's name; a maker left out needs none.
    """

    def __init__(self, **toolkits: MakerToolkit) -> None:
        """Store the toolkits."""
        self._toolkits = toolkits

    def toolkit_of(self, maker: str, architectures: Sequence[str]) -> MakerToolkit | None:
        """Return the toolkit of *maker*, or None when none was given."""
        return self._toolkits.get(maker)
