# choice_store_memory.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Provides a choice store that keeps the choice in memory."""

from __future__ import annotations

from typing import final

from .choice_text import read_choice, write_choice
from .device_choice import DeviceChoice


@final
class InMemoryChoiceStore:
    """Keeps the text a file would hold, so it refuses what a file store refuses."""

    def __init__(self, text: str | None = None) -> None:
        """Keep the stored *text*, None for a person who chose nothing."""
        self.text = text

    def read(self) -> DeviceChoice:
        """Return the choice of the text, an empty one when there is none."""
        return DeviceChoice() if self.text is None else read_choice(self.text)

    def write(self, choice: DeviceChoice) -> None:
        """Keep the text of *choice*."""
        self.text = write_choice(choice)

    def where(self) -> str:
        """Return the name of this store."""
        return "memory"
