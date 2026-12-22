# owner_dialog.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Asks the owner on their screen whether an entry may be opened, so no agent can answer for them."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from .model import Entry

if TYPE_CHECKING:
    import tkinter

K_WAIT_MS = 55_000


def question_for(entry: Entry, root: Path) -> str:
    """Returns what the owner reads before answering."""
    return (f"Open a {entry.priority} backlog entry?\n\n{entry.title}\n\n"
            f"Done when: {entry.done_when}\n\n{root}")


def ask_owner(
    entry: Entry, root: Path, *, wait_ms: int = K_WAIT_MS,
    open_window: Callable[[], "tkinter.Tk"] | None = None,
) -> bool:
    """Returns whether the owner allows the entry; no window and no answer both mean no.

    Args:
        wait_ms: How long the window waits before it closes itself.
        open_window: Returns the window to ask in; a new Tk window by default.
    """
    try:
        import tkinter
    except ImportError:
        return False
    try:
        window = (open_window or tkinter.Tk)()
    except (RuntimeError, tkinter.TclError):
        return False
    answers: list[bool] = []

    def answer(allowed: bool) -> None:
        """Keeps the answer and closes the window."""
        answers.append(allowed)
        window.destroy()

    window.title("Backlog: your permission")
    window.attributes("-topmost", True)
    tkinter.Label(window, text=question_for(entry, root), wraplength=460, justify="left",
                  padx=16, pady=12).pack()
    row = tkinter.Frame(window, pady=8)
    row.pack()
    tkinter.Button(row, text="Allow", width=10, command=lambda: answer(True)).pack(side="left", padx=6)
    refuse = tkinter.Button(row, text="Refuse", width=10, command=lambda: answer(False))
    refuse.pack(side="left", padx=6)
    refuse.focus_set()
    window.after(wait_ms, window.destroy)
    window.mainloop()
    return answers == [True]
