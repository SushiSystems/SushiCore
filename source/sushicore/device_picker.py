# device_picker.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Lets a person set the level of every device in one view of the terminal."""

from __future__ import annotations

import sys
from collections.abc import Callable, Sequence
from typing import Any, Protocol, final

from rich.console import Group
from rich.live import Live
from rich.table import Table as RichTable
from rich.text import Text

from .devices import DeviceChoice, DeviceLevel, DevicesError, MachineDevice
from .devices.device_board import DeviceBoard
from .key_reader import Key, KeyReader, current_key_reader
from .theme import Theme

#: The line under the devices.
K_KEYS = "\u2191/\u2193 device   \u2190/\u2192 level   m main   a automatic   enter save   esc cancel"


class DevicePicker(Protocol):
    """Asks a person for the choice of a machine's devices."""

    def pick(self, devices: Sequence[MachineDevice], choice: DeviceChoice) -> DeviceChoice | None:
        """Return the new choice, or None when the person left *choice* as it is.

        Args:
            devices: The devices of the machine, at least one.
        """
        ...


@final
class TerminalDevicePicker:
    """Draws one row to a device and follows the keys.

    Args:
        console: The CLI's console; its ``console`` is drawn on in the colours of its ``theme``.
        keys: Reads the keys; those of this terminal when None.
        reads_keys: Tells whether the standard input is a terminal; asks it when None. Windows says
            yes for an empty input too, so the drawing has to go to a terminal as well.
    """

    def __init__(self, console: Any, keys: KeyReader | None = None,
                 reads_keys: Callable[[], bool] | None = None) -> None:
        """Store what is drawn on and what reads the keys."""
        self._console = console
        self._keys = keys or current_key_reader()
        self._reads_keys = reads_keys or sys.stdin.isatty

    def pick(self, devices: Sequence[MachineDevice], choice: DeviceChoice) -> DeviceChoice | None:
        """Return the choice at the enter key, or None at escape.

        Raises:
            DevicesError: When nobody can press a key.
        """
        if not (self._reads_keys() and self._console.console.is_terminal):
            raise DevicesError("The picker needs a terminal. Name the device and its level instead.")
        board, theme = DeviceBoard(devices, choice), self._console.theme
        steps: dict[Key | str, Callable[[], None]] = {
            Key.UP: lambda: board.move(-1), Key.DOWN: lambda: board.move(1),
            Key.LEFT: lambda: board.raise_level(-1), Key.RIGHT: lambda: board.raise_level(1),
            "m": board.make_main, "a": board.forget,
        }
        with Live(_view(board, theme), console=self._console.console, auto_refresh=False,
                  screen=True) as live:
            while (key := self._keys.read()) not in (Key.ENTER, Key.ESCAPE, "q"):
                steps.get(key, lambda: None)()
                live.update(_view(board, theme), refresh=True)
        return board.choice if key is Key.ENTER else None


def _view(board: DeviceBoard, theme: Theme) -> Group:
    """Return the drawing of *board*: a title, one row to a device, and the keys."""
    table = RichTable.grid(padding=(0, 2))
    for row, selected in enumerate(board.selection().devices):
        focused = row == board.focus
        levels = Text(" ").join(
            Text(f" {level.value} ", style="reverse" if level is selected.level else theme.muted)
            for level in DeviceLevel)
        table.add_row(
            Text("\u203a" if focused else " ", style=theme.header),
            Text(selected.device.name, style=theme.header if focused else ""),
            Text(selected.device.kind.value, style=theme.muted), levels,
            Text("main" if selected.is_main else "", style=theme.success),
            Text("" if selected.is_chosen else "automatic", style=theme.muted))
    return Group(Text("Devices of this machine", style=theme.header), Text(""), table, Text(""),
                 Text(K_KEYS, style=theme.muted))
