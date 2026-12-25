# process_start.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Says when a process started, which tells it from a later one with the same number.

Standard library only: `build_gate.py` runs as a script and loads this file by its path.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

#: The right to ask a process for its exit code and its times.
K_QUERY_LIMITED_INFORMATION = 0x1000

#: The exit code Windows gives for a process that has not ended.
K_STILL_ACTIVE = 259

#: Where the start time and the state stand in `/proc/<pid>/stat`, counted after the program's name.
K_START_FIELD = 19
K_STATE_FIELD = 0

#: The states of a process that has ended and waits to be reaped.
K_ENDED_STATES = frozenset({"Z", "X"})


def start_of(pid: int) -> int | None:
    """Return when process *pid* started, in the system's own unit, or None when it is not running.

    A system that tells only that the process runs gives 0.
    """
    return _start_on_windows(pid) if sys.platform == "win32" else start_under_proc(pid)


def _start_on_windows(pid: int) -> int | None:
    """Return the creation time of *pid*, in units of 100 nanoseconds."""
    import ctypes
    library = ctypes.WinDLL("kernel32", use_last_error=True)
    library.OpenProcess.restype = ctypes.c_void_p
    process = library.OpenProcess(K_QUERY_LIMITED_INFORMATION, False, pid)
    if not process:
        return None
    handle, code = ctypes.c_void_p(process), ctypes.c_ulong()
    times = [ctypes.c_ulonglong() for _ in range(4)]
    try:
        library.GetExitCodeProcess(handle, ctypes.byref(code))
        if code.value != K_STILL_ACTIVE:
            return None
        library.GetProcessTimes(handle, *(ctypes.byref(time) for time in times))
        return times[0].value
    finally:
        library.CloseHandle(handle)


def start_under_proc(pid: int, proc: Path = Path("/proc")) -> int | None:
    """Return the start of *pid* in clock ticks since boot, read under *proc*."""
    try:
        stat = (proc / str(pid) / "stat").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None if proc.is_dir() else _runs(pid)
    fields = stat.rpartition(")")[2].split()
    return None if fields[K_STATE_FIELD] in K_ENDED_STATES else int(fields[K_START_FIELD])


def _runs(pid: int) -> int | None:
    """Return 0 when *pid* runs on a system without `/proc`, else None."""
    try:
        os.kill(pid, 0)
    except OSError:
        return None
    return 0
