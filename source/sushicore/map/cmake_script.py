# cmake_script.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Splits the text of a CMake file into the commands it calls."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import final


K_TOKEN = re.compile(
    r"""
    (?P<bracket_comment>\#\[(?P<comment_fence>=*)\[.*?\](?P=comment_fence)\])
  | (?P<comment>\#[^\n]*)
  | (?P<bracket>\[(?P<fence>=*)\[(?P<raw>.*?)\](?P=fence)\])
  | (?P<quoted>"(?:[^"\\]|\\.)*")
  | (?P<open>\()
  | (?P<close>\))
  | (?P<word>(?:[^\s()"\#\\]|\\.)+)
    """,
    re.VERBOSE | re.DOTALL,
)
K_DEFINITION_OPENERS = frozenset({"function", "macro"})
K_DEFINITION_CLOSERS = frozenset({"endfunction", "endmacro"})


@dataclass(frozen=True, slots=True)
class Argument:
    """Holds one argument of a command call and the line it is written on."""

    text: str
    line: int


@dataclass(frozen=True, slots=True)
class Command:
    """Holds one command call: its lower-cased name, its arguments and its line."""

    name: str
    arguments: tuple[Argument, ...]
    line: int


@final
class CMakeScript:
    """Reads the command calls of one CMake file, without evaluating them."""

    def __init__(self, text: str) -> None:
        """Keeps the text of the file to read."""
        self._text = text

    def commands(self) -> list[Command]:
        """Returns the calls made at file scope; the bodies of functions and macros are skipped."""
        calls: list[Command] = []
        name = ""
        name_line = 0
        arguments: list[Argument] = []
        depth = 0
        definitions = 0
        line = 1
        scanned = 0
        for match in K_TOKEN.finditer(self._text):
            line += self._text.count("\n", scanned, match.start())
            scanned = match.start()
            kind = match.lastgroup
            if kind in ("comment", "bracket_comment"):
                continue
            if depth == 0:
                if kind == "word":
                    name, name_line = match.group().lower(), line
                elif kind == "open" and name:
                    depth, arguments = 1, []
                continue
            if kind == "open":
                depth += 1
            elif kind == "close":
                depth -= 1
                if depth > 0:
                    continue
                if name in K_DEFINITION_OPENERS:
                    definitions += 1
                elif name in K_DEFINITION_CLOSERS:
                    definitions = max(0, definitions - 1)
                elif definitions == 0:
                    calls.append(Command(name, tuple(arguments), name_line))
                name = ""
            elif kind == "quoted":
                arguments.append(Argument(match.group()[1:-1], line))
            elif kind == "bracket":
                arguments.append(Argument(match.group("raw"), line))
            elif kind == "word":
                arguments.append(Argument(match.group(), line))
        return calls
