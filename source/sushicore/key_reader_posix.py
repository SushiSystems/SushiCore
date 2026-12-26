# key_reader_posix.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads single keys from a POSIX terminal."""

from __future__ import annotations

import codecs
import os
import sys
from collections.abc import Callable
from typing import final

from .key_reader import Key

#: What the arrows send, in both forms a terminal has.
K_SEQUENCES = {
    "\x1b[A": Key.UP, "\x1b[B": Key.DOWN, "\x1b[D": Key.LEFT, "\x1b[C": Key.RIGHT,
    "\x1bOA": Key.UP, "\x1bOB": Key.DOWN, "\x1bOD": Key.LEFT, "\x1bOC": Key.RIGHT,
    "\x1b": Key.ESCAPE, "\r": Key.ENTER, "\n": Key.ENTER,
}

#: The most bytes one key sends.
K_LONGEST_KEY = 16


@final
class PosixKeyReader:
    """Reads what one key sends, which a terminal hands over in one piece.

    Args:
        receive: Returns what the next key sends; the terminal of this process when None.
    """

    def __init__(self, receive: Callable[[], bytes] | None = None) -> None:
        """Store what receives a key."""
        self._receive = receive or _terminal_bytes

    def read(self) -> Key | str:
        """Return the next key, a character as itself."""
        text = codecs.decode(self._receive(), "utf-8", "replace")
        if text == "\x03":
            raise KeyboardInterrupt
        return K_SEQUENCES.get(text) or (text if len(text) == 1 and text.isprintable()
                                         else Key.OTHER)


def _terminal_bytes() -> bytes:
    """Return the bytes of the next key, read with the terminal in raw mode."""
    import termios
    import tty

    terminal = sys.stdin.fileno()
    before = termios.tcgetattr(terminal)
    try:
        tty.setraw(terminal)
        return os.read(terminal, K_LONGEST_KEY)
    finally:
        termios.tcsetattr(terminal, termios.TCSADRAIN, before)
