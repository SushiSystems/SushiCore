# process_tree.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Runs one command and ends what it left running, down to the processes its children started.

On Windows the processes share a job object that ends with its last handle, so they end even when
this process is killed. On Linux they are found by a variable of their environment, and stay in the
group of this process, so an interrupt from the terminal reaches them.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import uuid
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import IO, Any, final

#: The variable that marks the processes of a tree outside Windows.
K_MARKER = "SUSHICORE_PROCESS_TREE"

#: How often the marked processes are looked for, since one may start another while they are read.
K_SWEEPS = 20

#: Starts a process with its first thread halted, so it starts nothing before it is in the job.
K_CREATE_SUSPENDED = 0x00000004

#: The rights to put a process into a job, to end it and to let its threads run.
K_JOB_RIGHTS = 0x0100 | 0x0001 | 0x0800

#: The query that sets a job's limits, the limit that ends its processes with it, and its place.
K_EXTENDED_LIMITS = 9
K_KILL_ON_JOB_CLOSE = 0x2000
K_LIMIT_WORDS = 18
K_FLAGS_WORD = 2


@final
class ProcessTree:
    """Holds a started command and ends it, with the processes it started, when the block is left.

    Args:
        command: The program and its arguments, or one command line.
        cwd: The folder it runs in; this process's own when None.
        env: Its environment; this process's own when None.
        streams: The streams and the decoding of its output, as `subprocess.Popen` takes them.
    """

    def __init__(self, command: Sequence[str] | str, *, cwd: str | None = None,
                 env: Mapping[str, str] | None = None, **streams: Any) -> None:
        self._command = command if isinstance(command, str) else list(command)
        self._options = {"cwd": cwd, **streams}
        self._env = env
        self._holder: _Job | _Marked

    def __enter__(self) -> subprocess.Popen:
        """Start the command and return its process."""
        if sys.platform == "win32":
            self._process = subprocess.Popen(
                self._command, creationflags=K_CREATE_SUSPENDED, env=self._env, **self._options)
            self._holder = _Job(self._process.pid)
        else:
            self._holder = _Marked()
            self._process = subprocess.Popen(
                self._command, env=self._holder.environment(self._env), **self._options)
        return self._process

    def end(self) -> None:
        """End every process of the command that still runs."""
        self._holder.end()
        self._process.kill()

    def __exit__(self, *_exc: object) -> None:
        """End the command, close its streams and wait for it."""
        self.end()
        for stream in (self._process.stdin, self._process.stdout, self._process.stderr):
            if stream is not None:
                _close(stream)
        self._process.wait()


def _close(stream: IO[Any]) -> None:
    """Close *stream*, which may hold input that the ended process never read."""
    try:
        stream.close()
    except OSError:
        return


@final
class _Marked:
    """Finds the processes of one tree by a value in the environment each of them inherits."""

    def __init__(self) -> None:
        """Choose the value of this tree."""
        self._value = uuid.uuid4().hex

    def environment(self, given: Mapping[str, str] | None) -> dict[str, str]:
        """Return *given*, or this process's environment, with the values of this tree and those it is in."""
        env = dict(os.environ if given is None else given)
        outer = os.environ.get(K_MARKER, "")
        env[K_MARKER] = f"{outer}:{self._value}" if outer else self._value
        return env

    def end(self) -> None:
        """Kill the marked processes, again until none is found."""
        for _ in range(K_SWEEPS):
            found = marked_processes(self._value)
            if not found:
                return
            for pid in found:
                _kill(pid)


def marked_processes(value: str, proc: Path = Path("/proc")) -> list[int]:
    """Return the processes under *proc* whose environment holds *value*; none without `/proc`."""
    found: list[int] = []
    for folder in proc.glob("[0-9]*"):
        try:
            environment = (folder / "environ").read_bytes()
        except OSError:
            continue
        if value.encode() in environment:
            found.append(int(folder.name))
    return sorted(found)


def _kill(pid: int) -> None:
    """Kill process *pid*, which may have ended already."""
    try:
        os.kill(pid, getattr(signal, "SIGKILL", signal.SIGTERM))
    except OSError:
        return


@final
class _Job:
    """Holds the job object of one halted process and lets that process run once it is inside.

    A process the system refuses to put into the job runs outside it, and is then ended alone.
    """

    def __init__(self, pid: int) -> None:
        """Put process *pid* into a new job that ends with this process, then let it run."""
        import ctypes
        self._kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        for name in ("CreateJobObjectW", "OpenProcess"):
            getattr(self._kernel32, name).restype = ctypes.c_void_p
        limits = (ctypes.c_ulonglong * K_LIMIT_WORDS)()
        limits[K_FLAGS_WORD] = K_KILL_ON_JOB_CLOSE
        self._job = ctypes.c_void_p(self._kernel32.CreateJobObjectW(None, None))
        process = ctypes.c_void_p(self._kernel32.OpenProcess(K_JOB_RIGHTS, False, pid))
        self._kernel32.SetInformationJobObject(
            self._job, K_EXTENDED_LIMITS, ctypes.byref(limits), ctypes.sizeof(limits))
        self._kernel32.AssignProcessToJobObject(self._job, process)
        ctypes.WinDLL("ntdll").NtResumeProcess(process)
        self._kernel32.CloseHandle(process)

    def end(self) -> None:
        """End every process of the job and release it; a second call does nothing."""
        if self._job:
            self._kernel32.TerminateJobObject(self._job, 1)
            self._kernel32.CloseHandle(self._job)
            self._job = None
