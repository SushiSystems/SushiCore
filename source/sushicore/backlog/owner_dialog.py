# owner_dialog.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Asks the owner at the terminal whether an entry may be opened; without one nobody is asked."""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path

from .model import Entry

K_YES = ("y", "yes")


def question_for(entry: Entry, root: Path) -> str:
    """Returns what the owner reads before answering."""
    return (f"Open a {entry.priority} backlog entry?\n\n{entry.title}\n\n"
            f"Done when: {entry.done_when}\n\n{root}")


def is_at_terminal() -> bool:
    """Returns whether a person can read the question and type an answer."""
    return all(stream is not None and stream.isatty() for stream in (sys.stdin, sys.stdout))


def ask_owner(
    entry: Entry, root: Path, *, at_terminal: Callable[[], bool] = is_at_terminal,
    read: Callable[[str], str] = input,
) -> bool:
    """Returns whether the owner allows the entry; no terminal and no answer both mean no.

    Args:
        at_terminal: Tells whether there is a terminal to ask at.
        read: Prints a prompt and returns the line typed after it.
    """
    if not at_terminal():
        return False
    try:
        answer = read(f"{question_for(entry, root)}\n\nOpen it? [y/N] ")
    except (EOFError, KeyboardInterrupt):
        return False
    return answer.strip().casefold() in K_YES
