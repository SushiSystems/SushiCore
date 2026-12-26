# key_reader_memory.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Provides a key reader that types what it was given."""

from __future__ import annotations

from typing import final

from .key_reader import Key


@final
class InMemoryKeyReader:
    """Returns one key after the other; asking for more than it has is an error of the test."""

    def __init__(self, *keys: Key | str) -> None:
        """Keep the keys."""
        self._keys = iter(keys)

    def read(self) -> Key | str:
        """Return the next key."""
        return next(self._keys)
