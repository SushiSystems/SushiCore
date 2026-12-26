# exit_codes.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tells from an exit code how a program ended, and says it in words."""

from __future__ import annotations

import signal

from ..record.model import ProgramEnd

#: The lowest code Windows gives a program that an exception ended.
K_WINDOWS_EXCEPTION = 0xC0000000
#: What the codes a benchmark program dies with on Windows mean.
K_WINDOWS_MEANINGS = {
    0xC0000005: "it read or wrote memory that is not its own",
    0xC000001D: "it ran an instruction this processor does not have",
    0xC0000094: "it divided a whole number by zero",
    0xC00000FD: "it ran out of stack",
    0xC0000135: "a library it needs is not in the kit or on PATH",
    0xC0000139: "a library it found lacks a function it calls",
    0xC0000142: "a library it needs failed to start",
    0xC0000374: "it damaged its heap",
    0xC0000409: "it stopped itself after an error it could not handle",
}


def program_end(code: int) -> ProgramEnd:
    """Returns how a program with the exit code *code* ended.

    A code below zero is the signal that ended it, as `subprocess` gives it on Linux.
    """
    if code == 0:
        return ProgramEnd.FINISHED
    if code < 0 or code & 0xFFFFFFFF >= K_WINDOWS_EXCEPTION:
        return ProgramEnd.CRASHED
    return ProgramEnd.FAILED


def exit_meaning(code: int) -> str:
    """Returns what the exit code *code* says, or nothing for a code that says no more than itself."""
    if code < 0 and -code in {member.value for member in signal.Signals}:
        return f"the signal {signal.Signals(-code).name} ended it"
    return K_WINDOWS_MEANINGS.get(code & 0xFFFFFFFF, "")
