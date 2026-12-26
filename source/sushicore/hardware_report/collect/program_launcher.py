# program_launcher.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Runs one benchmark program to its end, its death or its time limit."""

from __future__ import annotations

import ctypes
import subprocess
import sys
import threading
import time
from collections import deque
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import IO, Protocol, final

from ...error_mode_api import ErrorModeApi

K_KEPT_LINES = 40
K_LINE_LENGTH = 300
#: How long a killed program, and the reading of its output, are waited for.
K_KILL_SECONDS = 30.0
#: Windows shows no window for a missing library (1) or for a crash (2) of a program started here.
K_QUIET_ERROR_MODE = 0x0001 | 0x0002


@final
@dataclass(frozen=True, slots=True)
class ProgramExit:
    """Holds how one run ended; `code` is None for a program killed at its limit or never started."""

    code: int | None
    seconds: float
    timed_out: bool = False
    last_lines: tuple[str, ...] = ()


class ProgramLauncher(Protocol):
    """Runs a program and waits for it."""

    def run(self, command: Sequence[str], folder: Path, environment: Mapping[str, str],
            timeout: float) -> ProgramExit:
        """Returns how *command* ended, killed once it has run for *timeout* seconds."""
        ...


@final
class ProcessLauncher:
    """Runs a program as a child process and keeps the last lines it printed."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        """Keeps the clock a run is timed with."""
        self._clock = clock

    def run(self, command: Sequence[str], folder: Path, environment: Mapping[str, str],
            timeout: float) -> ProgramExit:
        """Returns how *command* ended, killed once it has run for *timeout* seconds."""
        begun = self._clock()
        try:
            process = subprocess.Popen(
                list(command), cwd=folder, env=dict(environment), stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        except OSError as error:
            return ProgramExit(None, 0.0, last_lines=(str(error),))
        lines: deque[str] = deque(maxlen=K_KEPT_LINES)
        reader = threading.Thread(target=_keep_lines, args=(process.stdout, lines), daemon=True)
        reader.start()
        timed_out = False
        try:
            process.wait(timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            _kill(process)
        except BaseException:
            _kill(process)
            raise
        reader.join(K_KILL_SECONDS)
        code = None if timed_out else process.returncode
        return ProgramExit(code, self._clock() - begun, timed_out, tuple(lines))


def quiet_crash_windows(kernel32: ErrorModeApi | None = None, platform: str = sys.platform) -> None:
    """Lets a program that crashes end at once, where Windows would wait for a person to answer.

    The setting is inherited by the programs this process starts.
    """
    if platform != "win32":
        return
    api = kernel32 if kernel32 is not None else ctypes.WinDLL("kernel32")
    api.SetErrorMode(api.GetErrorMode() | K_QUIET_ERROR_MODE)


def _keep_lines(stream: IO[bytes], lines: deque[str]) -> None:
    """Reads *stream* to its end and keeps its last lines, each cut to a length."""
    with stream:
        for line in stream:
            lines.append(line.decode("utf-8", errors="replace").rstrip()[:K_LINE_LENGTH])


def _kill(process: subprocess.Popen[bytes]) -> None:
    """Kills *process* and waits a bounded time for it, since a hung driver may hold it."""
    process.kill()
    try:
        process.wait(K_KILL_SECONDS)
    except subprocess.TimeoutExpired:
        return
