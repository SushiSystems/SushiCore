# build_gate.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Admits one compile or link into the build only when the memory it will need is free.

Run as `python -I build_gate.py <state dir> [<cache options>] -- <command>`, the launcher
`build_admission` gives a tree. Edges are admitted in arrival order against what the running ones
hold and may still take; a `stop` file in the state folder fails every waiting edge. The reasoning is in
the build trees document in the version history, section `build_gate`.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import struct
import sys
import time
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING, Callable, Mapping, NamedTuple, final

if TYPE_CHECKING:
    from .edge_memory import HeldMemory
    from .proc import CommandRunner


def _load_sibling(name: str) -> ModuleType:
    """Returns the module `name`.py that sits beside this file, loaded by its path.

    The gate runs as `python -I`, which leaves its own folder off the import path, and importing the
    package would cost more than most host compiles.
    """
    path = Path(__file__).resolve().with_name(f"{name}.py")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_edge_memory = _load_sibling("edge_memory")
_forecast = _load_sibling("peak_forecast")
_memory = _load_sibling("memory_reading")
_need = _load_sibling("memory_need")
_proc = _load_sibling("proc")
_process_start = _load_sibling("process_start")
_quiet_console = _load_sibling("quiet_console")
_unit_peaks = _load_sibling("unit_peaks")
UnitPeaks = _unit_peaks.UnitPeaks
K_LEVELS = _unit_peaks.K_LEVELS
K_RESERVE_MB = _memory.K_RESERVE_MB
free_memory_mb = _memory.free_memory_mb

#: How the gate is started.
K_USAGE = ("build_gate.py <state dir> [--cache <ccache>] [--cache-option <option>] "
           "[--cache-device] -- <command...>")

#: The compiler cache's size cap, which ccache reads as CCACHE_MAXSIZE.
K_CACHE_SIZE = "5G"

#: Seconds between two admission checks of a waiting edge.
K_POLL = 0.25

#: Seconds the head of the queue may wait while lighter edges behind it are admitted around it.
K_BACKFILL_WINDOW = 10.0

#: Seconds a write of the state waits for a program that has the file open, and between two tries.
K_PATIENCE = 10.0
K_RETRY = 0.02

K_PEAKS = "unit_peaks.json"
K_LEDGER = "ledger.json"
K_LOCK = "gate.lock"

#: While this file exists in the state folder, the gate admits nothing.
K_STOP = "stop"

#: The absolute object paths, one a line, whose compiles the gate gives `-ftime-trace`.
K_TIME_TRACE = "time_trace.txt"


def edge_of(command: list[str]) -> tuple[str, str]:
    """Returns the kind of the edge *command* runs and the key its peak is kept under."""
    device = any(arg == "-fsycl" or arg.startswith("-fsycl-targets") for arg in command)
    link = "-c" not in command
    if link:
        key = next((arg[5:] for arg in command if arg.lower().startswith(("/out:", "-out:"))), "")
        if not key and "-o" in command:
            key = command[command.index("-o") + 1]
    else:
        key = command[command.index("-c") + 1] if command.index("-c") + 1 < len(command) else ""
    kind = ("device_" if device else "host_") + ("link" if link else "compile")
    # The same unit peaks differently at another optimisation level, so the level is in its key.
    level = next((arg for arg in reversed(command) if arg in K_LEVELS), "")
    return kind, key.replace("\\", "/").lower() + (f" {level}" if level else "")


def trace_key(path: Path | str) -> str:
    """Returns the key a time-trace request holds for the object *path*: absolute, forward
    slashes, lower case."""
    return Path(os.path.abspath(path)).as_posix().lower()


def wants_time_trace(kind: str, key: str, requested: set[str]) -> bool:
    """Returns whether the edge *key* of *kind* is a compile whose unit is in *requested*.

    The unit is the key without its trailing optimisation level. `run` passes the trace key of
    the compile's object.
    """
    if not kind.endswith("compile"):
        return False
    return _unit_peaks.source_of(key) in requested


def _requested_units(state: Path) -> set[str]:
    """Returns the object keys the state folder's `time_trace.txt` lists, none when it is absent."""
    try:
        lines = (state / K_TIME_TRACE).read_text(encoding="utf-8").splitlines()
    except OSError:
        return set()
    return {line.strip() for line in lines if line.strip()}


@final
class Locked:
    """Holds the state directory's lock file for the length of a `with` block."""

    def __init__(self, state: Path) -> None:
        self._path = state / K_LOCK

    def __enter__(self) -> "Locked":
        self._file = open(self._path, "a+b")
        if sys.platform == "win32":
            import msvcrt
            while True:
                try:
                    self._file.seek(0)
                    msvcrt.locking(self._file.fileno(), msvcrt.LK_LOCK, 1)
                    break
                except OSError:
                    continue
        else:
            import fcntl
            fcntl.flock(self._file, fcntl.LOCK_EX)
        return self

    def __exit__(self, *_exc: object) -> None:
        if sys.platform == "win32":
            import msvcrt
            self._file.seek(0)
            msvcrt.locking(self._file.fileno(), msvcrt.LK_UNLCK, 1)
        self._file.close()


def read_state(path: Path, empty: dict) -> dict:
    """Returns the JSON object at *path*, or *empty* when it cannot be read."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return empty


def _write(path: Path, data: dict) -> None:
    """Replaces the JSON object at *path*, waiting up to K_PATIENCE for a program that has it open."""
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data), encoding="utf-8")
    give_up = time.monotonic() + K_PATIENCE
    while True:
        try:
            os.replace(temporary, path)
            return
        except PermissionError:
            if time.monotonic() >= give_up:
                raise
            time.sleep(K_RETRY)


def read_peaks(state: Path) -> UnitPeaks:
    """Returns the peaks the state folder holds, an empty table when it holds none it can read."""
    return UnitPeaks.from_json(read_state(state / K_PEAKS, {}))


def _drop_ended(ledger: dict, start_of: Callable[[int], int | None]) -> None:
    """Removes from *ledger* each edge whose process ended, though a new one may bear its number.

    `started` holds when the process of each edge started. An edge it does not name was written by a
    gate that recorded no start, and is judged by its number alone.
    """
    started = ledger.setdefault("started", {})
    running, queue = ledger["running"], ledger["queue"]

    def runs(pid: str) -> bool:
        now = start_of(int(pid))
        return now is not None and started.get(pid) in (None, now)

    for pid in [pid for pid in running if not runs(pid)]:
        del running[pid]
    queue[:] = [entry for entry in queue if runs(str(entry[0]))]
    kept = {*running, *(str(entry[0]) for entry in queue)}
    for pid in [pid for pid in started if pid not in kept]:
        del started[pid]


def admit(
    ledger: dict, me: int, expected: int, free_mb: int, now: float,
    *, start_of: Callable[[int], int | None] = _process_start.start_of,
    held_by: Callable[[int], HeldMemory | None] = _edge_memory.held_by,
) -> bool:
    """Admits *me* into *ledger* when the memory it needs is free and its turn has come.

    *start_of* answers when a process id started, None when it is not running, and *held_by* what its
    edge holds; the defaults ask the system. What it needs free is what it and the running edges may still take,
    less what they hold, over the reserve. Its turn has come when it heads the queue, or when it
    fits and the head has waited less than the backfill window. An edge alone is always admitted.
    """
    running = ledger.setdefault("running", {})
    queue = ledger.setdefault("queue", [])
    _drop_ended(ledger, start_of)
    ledger["started"][str(me)] = start_of(me)
    if not running and not queue:
        ledger["lowest_free"] = free_mb
    ledger["lowest_free"] = min(free_mb, ledger.get("lowest_free", free_mb))
    mine = next((entry for entry in queue if entry[0] == me), None)
    if mine is None:
        queue.append([me, expected, now])
    else:
        mine[1] = expected
    growths = [_need.growth_left(peak, held_by(int(pid))) for pid, peak in running.items()]
    fits = _need.memory_need([expected, *growths]) <= free_mb - K_RESERVE_MB
    head = queue[0]
    if head[0] == me:
        if running and not fits:
            return False
    elif not fits or now - head[2] >= K_BACKFILL_WINDOW:
        return False
    queue[:] = [entry for entry in queue if entry[0] != me]
    running[str(me)] = expected
    return True


#: A SYCL kernel submission instantiated in an object, as MSVC and Itanium mangle it.
K_KERNEL_SUBMISSION = re.compile(
    rb"\?\?\$(parallel_for|single_task)@[^\x00]{0,4096}?@handler@_V1@sycl@@"
    rb"|_ZN4sycl3_V17handler(12parallel_for|11single_task)")


K_ELF_MAGIC = b"\x7fELF"
K_COFF_MACHINES = (0x014C, 0x8664, 0xAA64)  # i386, AMD64, ARM64
K_BIGOBJ_SIGNATURE = (0x0000, 0xFFFF)


def _c_string(data: bytes, start: int) -> bytes:
    """Returns the NUL-terminated string at *start* in *data*."""
    end = data.find(b"\x00", start)
    return data[start:end if end >= 0 else len(data)]


def _elf64_defined(data: bytes) -> list[bytes]:
    """Returns the names an ELF64 little-endian object's symbol tables define."""
    shoff, = struct.unpack_from("<Q", data, 0x28)
    shentsize, shnum = struct.unpack_from("<HH", data, 0x3A)
    if shnum == 0 and shoff:
        # Extended numbering: the count is the first section header's sh_size.
        shnum = struct.unpack_from("<Q", data, shoff + 32)[0]
    sections = [struct.unpack_from("<IIQQQQIIQQ", data, shoff + i * shentsize)
                for i in range(shnum)]
    names: list[bytes] = []
    for _, kind, _, _, offset, size, link, _, _, entsize in sections:
        if kind != 2 or not entsize:  # SHT_SYMTAB
            continue
        strtab = sections[link][4]
        for at in range(offset, offset + size, entsize):
            name, _, _, shndx = struct.unpack_from("<IBBH", data, at)
            if shndx != 0 and name:  # SHN_UNDEF names a reference, not a definition
                names.append(_c_string(data, strtab + name))
    return names


def _coff_defined(data: bytes, symbols: int, count: int, record: int, section_format: str,
                  section_at: int) -> list[bytes]:
    """Returns the names a COFF symbol table of *count* records of *record* bytes defines."""
    strings = symbols + count * record
    names: list[bytes] = []
    index = 0
    while index < count:
        at = symbols + index * record
        section, = struct.unpack_from(section_format, data, at + section_at)
        aux = data[at + record - 1]
        if section > 0:
            if data[at:at + 4] == b"\x00\x00\x00\x00":
                names.append(_c_string(data, strings + struct.unpack_from("<I", data, at + 4)[0]))
            else:
                names.append(data[at:at + 8].rstrip(b"\x00"))
        index += 1 + aux
    return names


def defined_symbols(data: bytes) -> list[bytes] | None:
    """Returns the symbol names the object *data* defines, or None when it is not ELF64 or COFF.

    A name only an undefined entry or the debug information carries is not returned.
    """
    try:
        if data[:4] == K_ELF_MAGIC:
            if data[4:6] != b"\x02\x01":  # ELFCLASS64, ELFDATA2LSB
                return None
            return _elf64_defined(data)
        if struct.unpack_from("<HH", data, 0) == K_BIGOBJ_SIGNATURE and len(data) >= 56:
            symbols, count = struct.unpack_from("<II", data, 48)
            return _coff_defined(data, symbols, count, 20, "<i", 12)
        machine, = struct.unpack_from("<H", data, 0)
        if machine in K_COFF_MACHINES:
            symbols, count = struct.unpack_from("<II", data, 8)
            return _coff_defined(data, symbols, count, 18, "<h", 12)
    except (struct.error, IndexError):
        return None
    return None


def kernel_submission_of(data: bytes) -> str:
    """Returns the first SYCL kernel submission the object bytes *data* instantiate, or "".

    Only the symbols the object defines count: debug information names the submissions it
    merely references.
    """
    names = defined_symbols(data)
    for name in [data] if names is None else names:
        if found := K_KERNEL_SUBMISSION.search(name):
            return found.group(0)[:160].decode("ascii", "replace")
    return ""


def kernel_submission_in(obj: Path) -> str:
    """Returns the first SYCL kernel submission a host-only object instantiates, or "".

    A unit compiled without a device pass that instantiates a kernel submission defines a copy
    with no device image behind it. The linker may keep that copy over a device unit's, and the
    kernel is then missing at run time with nothing in the build to say so. Only the symbols the
    object defines count: debug information names the submissions it merely references.
    """
    try:
        data = obj.read_bytes()
    except OSError:
        return ""
    return kernel_submission_of(data)


def object_of(command: list[str]) -> Path | None:
    """Returns the object a compile *command* writes, from its `-o`, or None."""
    if "-o" in command and command.index("-o") + 1 < len(command):
        return Path(command[command.index("-o") + 1])
    return None


class CompilerCache(NamedTuple):
    """The compiler cache of a tree, and which commands it answers.

    Attributes:
        program: The ccache executable, or "" for none.
        device: Whether a device compile is cached too, which needs a passed determinism trial.
        option: The option a driver takes the cache by, for a command whose line no cache can read;
            "" puts the cache before the command.
    """

    program: str = ""
    device: bool = False
    option: str = ""

    def answers(self, kind: str) -> bool:
        """Returns whether an edge of *kind* may come out of the cache.

        A driver that takes the cache by an option starts it for its host compiles alone.
        """
        return bool(self.program) and (
            kind == "host_compile" or (self.device and not self.option and kind == "device_compile"))

    def put_before(self, command: list[str]) -> list[str]:
        """Returns *command* with the cache in it."""
        if self.option:
            return [command[0], self.option, self.program, *command[1:]]
        return [self.program, *command]


def cached(command: list[str], kind: str, cache: CompilerCache, state: Path,
           *, environ: Mapping[str, str] | None = None) -> tuple[list[str], dict | None]:
    """Returns *command* run through *cache*, and the environment it needs, None when it is not.

    Unless the environment says otherwise, the cache sits beside the gate's state folder and checks
    the compiler by content. *environ* holds the variables the cache settings are read from; the
    process environment when None.
    """
    if not cache.answers(kind):
        return command, None
    defaults = {"CCACHE_DIR": str(state.parent / "ccache"), "CCACHE_MAXSIZE": K_CACHE_SIZE,
                "CCACHE_COMPILERCHECK": "content", "CCACHE_SLOPPINESS": "pch_defines,time_macros"}
    # A setting the environment already makes, such as a CI job's cache folder, is kept.
    settings = {**defaults, **(os.environ if environ is None else environ)}
    return cache.put_before(command), settings


def _wait_for_turn(state: Path, me: int, kind: str, key: str) -> bool:
    """Waits until the gate admits *me* to run the edge *key* of *kind*; False when it is stopped.

    The peak of an edge not measured yet is forecast again whenever another edge was measured.
    """
    forecast = _forecast.ForecastWatch(kind, key, lambda: read_peaks(state),
                                       lambda: _changed_at(state / K_PEAKS))
    while True:
        if (state / K_STOP).exists():
            print(f"build_gate: {state / K_STOP} exists; not starting {key}", file=sys.stderr)
            with Locked(state):
                ledger = read_state(state / K_LEDGER, {})
                ledger["queue"] = [entry for entry in ledger.get("queue", []) if entry[0] != me]
                ledger.get("started", {}).pop(str(me), None)
                _write(state / K_LEDGER, ledger)
            return False
        with Locked(state):
            ledger = read_state(state / K_LEDGER, {})
            admitted = admit(ledger, me, forecast.peak_mb(), free_memory_mb(), time.time())
            _write(state / K_LEDGER, ledger)
        if admitted:
            return True
        time.sleep(K_POLL)


def _changed_at(path: Path) -> int | None:
    """Returns when *path* was last written, in nanoseconds, or None while it does not exist."""
    try:
        return path.stat().st_mtime_ns
    except OSError:
        return None


def run(
    state: Path, command: list[str], cache: CompilerCache = CompilerCache(), *,
    requested: set[str] | None = None, runner: CommandRunner | None = None,
) -> int:
    """Runs *command* once the gate admits it, records its peak and returns its exit code.

    *requested* holds the trace keys of the objects whose compiles are time-traced; None reads
    them from the state folder's `time_trace.txt`. The compile runs in its tree, so its object
    path is taken from the working directory. *runner* spawns the command; the real one when None.
    """
    state.mkdir(parents=True, exist_ok=True)
    kind, key = edge_of(command)
    me = os.getpid()
    if not _wait_for_turn(state, me, kind, key):
        return 1

    meter = _edge_memory.PeakMeter()
    written = object_of(command)
    traced = written is not None and wants_time_trace(
        kind, trace_key(written), _requested_units(state) if requested is None else requested)
    if traced:
        # A cache hit writes no trace, so a traced compile runs the compiler itself.
        command, cache = [*command, "-ftime-trace"], CompilerCache()
    command, env = cached(command, kind, cache, state)
    try:
        code = (runner if runner is not None else _proc.Runner(_quiet_console.QuietConsole(), "build_gate")).run(command, None, env)
        obj = object_of(command) if code == 0 and kind == "host_compile" else None
        if obj is not None and (submission := kernel_submission_in(obj)):
            print(f"build_gate: {key} is compiled without a device pass but instantiates a "
                  f"kernel submission ({submission}); list it among the device sources or move "
                  f"the instantiation into the module that owns the kernel.", file=sys.stderr)
            obj.unlink(missing_ok=True)
            code = 1
    finally:
        peak = meter.peak_mb()
        with Locked(state):
            ledger = read_state(state / K_LEDGER, {})
            for part in ("running", "started"):
                ledger.get(part, {}).pop(str(me), None)
            _write(state / K_LEDGER, ledger)
            if peak:
                peaks = read_peaks(state)
                # Only a host compile can be answered by the cache; see UnitPeaks.record.
                peaks.record(kind, key, peak, exact=env is None)
                _write(state / K_PEAKS, peaks.to_json())
    return code


def parse_command_line(argv: list[str]) -> tuple[Path, list[str], CompilerCache] | None:
    """Returns the state folder, the command and the cache *argv* names, or None when it is malformed.

    *argv* reads as :data:`K_USAGE` says, after the program.
    """
    cache = CompilerCache()
    rest = argv[2:]
    while rest and rest[0] != "--":
        if rest[0] == "--cache" and len(rest) > 1:
            cache, rest = cache._replace(program=rest[1]), rest[2:]
        elif rest[0] == "--cache-option" and len(rest) > 1:
            cache, rest = cache._replace(option=rest[1]), rest[2:]
        elif rest[0] == "--cache-device":
            cache, rest = cache._replace(device=True), rest[1:]
        else:
            return None
    if len(argv) < 2 or len(rest) < 2 or rest[0] != "--":
        return None
    return Path(argv[1]), rest[1:], cache


def main(argv: list[str]) -> int:
    """Runs the command line :data:`K_USAGE` describes and returns the exit code of its command."""
    parsed = parse_command_line(argv)
    if parsed is None:
        print(f"usage: {K_USAGE}", file=sys.stderr)
        return 2
    return run(*parsed)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
