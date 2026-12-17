# edge_memory.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads what one gated edge and every process it starts hold in memory, now and at its peak.

Standard library only: `build_gate.py` runs as a script and loads this file by its path.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import NamedTuple, final

#: The name of the job object that holds the edge of one gate process.
K_JOB_NAME = "Local\\sushicore-build-gate-{pid}"

#: The job object queries: its limits and peak, and the memory it holds now beside its peak.
K_EXTENDED_LIMITS = 9
K_MEMORY_USAGE = 28

#: The right to query a job object another process made.
K_JOB_QUERY = 0x0004


class HeldMemory(NamedTuple):
    """What an edge holds now and the most it has held so far, in megabytes."""

    now: int
    peak: int


def _kernel32():
    """Return kernel32 with the job functions typed, so a handle keeps all of its bits."""
    import ctypes
    library = ctypes.WinDLL("kernel32", use_last_error=True)
    handle, word, text = ctypes.c_void_p, ctypes.c_ulong, ctypes.c_wchar_p
    for name, result, arguments in (
        ("CreateJobObjectW", handle, [handle, text]),
        ("OpenJobObjectW", handle, [word, ctypes.c_int, text]),
        ("AssignProcessToJobObject", ctypes.c_int, [handle, handle]),
        ("GetCurrentProcess", handle, []),
        ("QueryInformationJobObject", ctypes.c_int, [handle, ctypes.c_int, handle, word, handle]),
        ("CloseHandle", ctypes.c_int, [handle]),
    ):
        function = getattr(library, name)
        function.restype, function.argtypes = result, arguments
    return library


def _query(library, job: int, what: int, words: int) -> list[int] | None:
    """Return the *words* 64-bit words the query *what* of *job* fills, None when it is refused."""
    import ctypes
    buffer = (ctypes.c_ulonglong * words)()
    done = library.QueryInformationJobObject(job, what, buffer, ctypes.sizeof(buffer), None)
    return list(buffer) if done else None


@final
class PeakMeter:
    """Measures the peak memory of this process and every process it starts, in megabytes.

    On Windows the processes share a job object named after this process, which `held_by` opens from
    the other gate processes.
    """

    def __init__(self) -> None:
        """Put this process, and so every process it starts, into its job object."""
        self._job = None
        if sys.platform == "win32":
            self._library = _kernel32()
            self._job = self._library.CreateJobObjectW(None, K_JOB_NAME.format(pid=os.getpid()))
            if self._job:
                self._library.AssignProcessToJobObject(self._job, self._library.GetCurrentProcess())

    def peak_mb(self) -> int:
        """Return the peak so far: committed memory of the job on Windows, resident set on Linux."""
        if sys.platform != "win32":
            import resource
            return resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss >> 10
        # JOBOBJECT_EXTENDED_LIMIT_INFORMATION is 144 bytes and ends with PeakJobMemoryUsed.
        limits = _query(self._library, self._job, K_EXTENDED_LIMITS, 18) if self._job else None
        return limits[17] >> 20 if limits else 0


def held_by(pid: int) -> HeldMemory | None:
    """Return what the edge of the gate process *pid* holds, None when the system does not say.

    The figures are of the kind `PeakMeter` records: committed memory of the job on Windows, the
    largest resident set among the started processes on Linux.
    """
    return _held_by_job(pid) if sys.platform == "win32" else held_by_children(pid)


def _held_by_job(pid: int) -> HeldMemory | None:
    """Return what the job object of the gate process *pid* holds."""
    library = _kernel32()
    job = library.OpenJobObjectW(K_JOB_QUERY, False, K_JOB_NAME.format(pid=pid))
    if not job:
        return None
    usage = _query(library, job, K_MEMORY_USAGE, 2)
    library.CloseHandle(job)
    return HeldMemory(usage[0] >> 20, usage[1] >> 20) if usage else None


def held_by_children(pid: int, proc: Path = Path("/proc")) -> HeldMemory | None:
    """Return the largest resident set among the descendants of *pid*, read under *proc*."""
    waiting, found = _children(pid, proc), []
    while waiting:
        child = waiting.pop()
        waiting += _children(child, proc)
        found += _resident(child, proc)
    if not found:
        return None
    return HeldMemory(max(held.now for held in found), max(held.peak for held in found))


def _children(pid: int, proc: Path) -> list[int]:
    """Return the processes *pid* started that still run, none when the system does not list them."""
    try:
        text = (proc / str(pid) / "task" / str(pid) / "children").read_text(encoding="ascii")
    except OSError:
        return []
    return [int(word) for word in text.split()]


def _resident(pid: int, proc: Path) -> list[HeldMemory]:
    """Return the resident set of *pid* now and at its peak, nothing when it has ended."""
    try:
        lines = (proc / str(pid) / "status").read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    sizes = {name: int(rest.split()[0]) >> 10 for name, _, rest in (line.partition(":") for line in lines)
             if name in ("VmRSS", "VmHWM")}
    return [HeldMemory(sizes["VmRSS"], sizes["VmHWM"])] if len(sizes) == 2 else []
