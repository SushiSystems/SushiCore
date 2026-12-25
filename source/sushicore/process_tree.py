# process_tree.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Runs one command so that no process it starts outlives it.

On Windows the processes share a job object that ends with its last handle, so they end even when
this process is killed. Elsewhere they share a session, which is ended when the block is left.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
from collections.abc import Mapping, Sequence
from typing import IO, Any, final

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
    """Holds a started command and ends it, with every process it started, when the block is left.

    Args:
        command: The program and its arguments.
        cwd: The folder it runs in; this process's own when None.
        env: Its environment; this process's own when None.
        stdin, stdout, stderr: Its streams, as `subprocess.Popen` takes them.
        text: The keywords that make `Popen` decode its output.
    """

    def __init__(self, command: Sequence[str], *, cwd: str | None = None,
                 env: Mapping[str, str] | None = None, stdin: IO[str] | int | None = None,
                 stdout: int | None = None, stderr: int | None = None, **text: Any) -> None:
        self._command = list(command)
        self._options = {"cwd": cwd, "env": env, "stdin": stdin, "stdout": stdout, "stderr": stderr, **text}
        self._job: _Job | None = None

    def __enter__(self) -> subprocess.Popen:
        """Start the command and return its process."""
        if sys.platform == "win32":
            self._process = subprocess.Popen(self._command, creationflags=K_CREATE_SUSPENDED, **self._options)
            self._job = _Job(self._process.pid)
        else:
            self._process = subprocess.Popen(self._command, start_new_session=True, **self._options)
        return self._process

    def __exit__(self, *_exc: object) -> None:
        """End every process of the command that still runs."""
        if self._job is not None:
            self._job.end()
        else:
            _end_session(self._process.pid)
        for stream in (self._process.stdout, self._process.stderr):
            if stream is not None:
                stream.close()
        self._process.wait()


def _end_session(leader: int) -> None:
    """Kill the process group of *leader*, which may have ended already."""
    try:
        os.killpg(leader, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        return


@final
class _Job:
    """Holds the job object of one halted process and lets that process run once it is inside."""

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
        """End every process of the job and release it."""
        self._kernel32.TerminateJobObject(self._job, 1)
        self._kernel32.CloseHandle(self._job)
