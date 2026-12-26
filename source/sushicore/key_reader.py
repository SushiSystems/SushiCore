# key_reader.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Defines how a command reads single keys, and gives the reader of this platform."""

from __future__ import annotations

import os
from enum import Enum, auto
from typing import Protocol, final


@final
class Key(Enum):
    """The keys that are no character."""

    UP = auto()
    DOWN = auto()
    LEFT = auto()
    RIGHT = auto()
    ENTER = auto()
    ESCAPE = auto()
    OTHER = auto()


class KeyReader(Protocol):
    """Waits for a key without waiting for the end of the line."""

    def read(self) -> Key | str:
        """Return the next key, a character as itself."""
        ...


def current_key_reader() -> KeyReader:
    """Return the reader of the terminal of this process."""
    if os.name == "nt":
        from .key_reader_windows import WindowsKeyReader

        return WindowsKeyReader()
    from .key_reader_posix import PosixKeyReader

    return PosixKeyReader()
