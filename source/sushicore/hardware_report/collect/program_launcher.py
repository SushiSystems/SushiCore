# program_launcher.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Runs one benchmark program to its end, its death or its limits."""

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
from .run_limits import Patience, RunLimits

K_KEPT_LINES = 40
K_LINE_LENGTH = 300
#: How long a killed program, and the reading of its output, are waited for.
K_KILL_SECONDS = 30.0
#: How often a running program is looked at.
K_LOOK_SECONDS = 0.5
#: Windows shows no window for a missing library (1) or for a crash (2) of a program started here.
K_QUIET_ERROR_MODE = 0x0001 | 0x0002


@final
@dataclass(frozen=True, slots=True)
class ProgramExit:
    """Holds how one run ended; `code` is None for a program that was stopped or never started.

    `stopped` says why a program was killed, and is empty for one that ended by itself.
    """

    code: int | None
    seconds: float
    stopped: str = ""
    last_lines: tuple[str, ...] = ()


class ProgramLauncher(Protocol):
    """Runs a program and waits for it."""

    def run(self, command: Sequence[str], folder: Path, environment: Mapping[str, str],
            results: Path, limits: RunLimits) -> ProgramExit:
        """Returns how *command* ended, killed once it passed one of *limits*.

        Args:
            command: The program and its arguments.
            folder: The folder it runs in.
            environment: The whole environment it gets.
            results: The file it writes its results to; its growth shows that the program goes on.
            limits: How long it may run, and how long without a new result.
        """
        ...


@final
class ProcessLauncher:
    """Runs a program as a child process and keeps the last lines it printed."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        """Keeps the clock a run is timed with."""
        self._clock = clock

    def run(self, command: Sequence[str], folder: Path, environment: Mapping[str, str],
            results: Path, limits: RunLimits) -> ProgramExit:
        """Returns how *command* ended, killed once it passed one of *limits*."""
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
        try:
            stopped = self._watch(process, results, Patience(limits, begun))
        except BaseException:
            _kill(process)
            raise
        if stopped:
            _kill(process)
        reader.join(K_KILL_SECONDS)
        code = None if stopped else process.returncode
        return ProgramExit(code, self._clock() - begun, stopped, tuple(lines))

    def _watch(self, process: subprocess.Popen[bytes], results: Path, patience: Patience) -> str:
        """Waits for *process* and returns why it is to be stopped, or an empty text at its end."""
        while True:
            try:
                process.wait(K_LOOK_SECONDS)
                return ""
            except subprocess.TimeoutExpired:
                if stopped := patience.lost(self._clock(), _bytes_of(results)):
                    return stopped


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


def _bytes_of(path: Path) -> int:
    """Returns the size of the file at *path*, or 0 while there is none."""
    try:
        return path.stat().st_size
    except OSError:
        return 0


def _kill(process: subprocess.Popen[bytes]) -> None:
    """Kills *process* and waits a bounded time for it, since a hung driver may hold it."""
    process.kill()
    try:
        process.wait(K_KILL_SECONDS)
    except subprocess.TimeoutExpired:
        return
