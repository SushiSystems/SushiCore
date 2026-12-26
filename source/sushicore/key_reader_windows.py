# key_reader_windows.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads single keys from a Windows console."""

from __future__ import annotations

from collections.abc import Callable
from typing import final

from .key_reader import Key

#: What comes before the code of a key that is no character.
K_PREFIXES = ("\x00", "\xe0")

#: The codes of the arrows behind a prefix.
K_ARROWS = {"H": Key.UP, "P": Key.DOWN, "K": Key.LEFT, "M": Key.RIGHT}

K_NAMED = {"\r": Key.ENTER, "\n": Key.ENTER, "\x1b": Key.ESCAPE}


@final
class WindowsKeyReader:
    """Reads the console's keys through the C runtime.

    Args:
        character: Returns the next character of the console; the C runtime's when None.
    """

    def __init__(self, character: Callable[[], str] | None = None) -> None:
        """Store what reads a character."""
        self._character = character or _console_character

    def read(self) -> Key | str:
        """Return the next key, a character as itself."""
        first = self._character()
        if first in K_PREFIXES:
            return K_ARROWS.get(self._character(), Key.OTHER)
        if first == "\x03":
            raise KeyboardInterrupt
        return K_NAMED.get(first, first)


def _console_character() -> str:
    """Return the next character of the console, without echo."""
    import msvcrt

    return msvcrt.getwch()
