# test_build_gate.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The memory gate admits an edge only when its measured peak fits, in arrival order."""

from __future__ import annotations

import struct
import sys
import threading
from pathlib import Path

import pytest

from sushicore import build_gate, memory_reading
from sushicore.console_memory import RecordingConsole
from sushicore.edge_memory import HeldMemory
from sushicore.proc_memory import RecordingRunner

K_STATE = Path("tree") / "build_gate"

#: A cache that stands before the compiler and answers host compiles alone.
K_CCACHE = build_gate.CompilerCache("ccache")


def _all_alive(pid: int) -> int:
    """Make every fake pid a process that has run since time 1."""
    return 1


def _all_alive_but_two(pid: int) -> int | None:
    """Make every fake pid but 2 a running process."""
    return None if pid == 2 else 1


def _two_is_another_process(pid: int) -> int:
    """Make every fake pid a running process, 2 one that started later."""
    return 9 if pid == 2 else 1


def _nothing_known(pid: int) -> None:
    """Say nothing about what a fake pid holds, so it may still take its whole reservation."""


def _admit(ledger: dict, me: int, expected: int, free_mb: int, now: float, *, start_of=_all_alive,
           held_by=_nothing_known) -> bool:
    """Ask the gate to admit *me* without asking the system about the fake pids."""
    return build_gate.admit(ledger, me, expected, free_mb, now, start_of=start_of, held_by=held_by)


def _busy_ledger() -> dict:
    """Return a ledger in which edge 2 runs with a reservation of 8000 of 10000 free."""
    ledger: dict = {}
    _admit(ledger, 2, 8000, 10000, 1.0)
    return ledger


def _ledger_with_a_heavy_head_waiting() -> dict:
    """Return a ledger in which edge 2 runs and the heavy edge 3 heads the queue since time 0."""
    ledger: dict = {}
    _admit(ledger, 2, 6000, 10000, 0.0)
    _admit(ledger, 3, 8000, 10000, 0.0)
    return ledger


@pytest.mark.small
def test_an_edge_that_fits_is_admitted_and_reserved():
    ledger: dict = {}
    assert _admit(ledger, 2, 3000, 10000, 1.0)
    assert ledger["running"] == {"2": 3000}


@pytest.mark.small
def test_an_edge_that_does_not_fit_waits_while_the_running_ones_run():
    ledger = _busy_ledger()
    assert not _admit(ledger, 3, 8000, 10000, 1.0)


@pytest.mark.small
def test_a_waiting_edge_is_admitted_when_the_running_ones_end():
    ledger = _busy_ledger()
    assert _admit(ledger, 3, 8000, 10000, 2.0, start_of=_all_alive_but_two)


@pytest.mark.small
def test_regression_b223_a_dead_edge_whose_number_another_process_took_holds_nothing():
    """The number alone was asked for, so the edge ran for ever and every compile waited."""
    ledger = _busy_ledger()
    assert _admit(ledger, 3, 8000, 10000, 2.0, start_of=_two_is_another_process)


@pytest.mark.small
def test_a_dead_head_whose_number_another_process_took_leaves_the_queue():
    ledger: dict = {}
    _admit(ledger, 1, 6000, 10000, 0.0)
    _admit(ledger, 2, 8000, 10000, 0.0)
    late = build_gate.K_BACKFILL_WINDOW + 1.0
    assert _admit(ledger, 3, 500, 10000, late, start_of=_two_is_another_process)
    assert (ledger["queue"], set(ledger["started"])) == ([], {"1", "3"})


@pytest.mark.small
def test_an_edge_of_a_gate_that_recorded_no_start_is_judged_by_its_number():
    ledger = _busy_ledger()
    del ledger["started"]
    assert not _admit(ledger, 3, 8000, 10000, 2.0)
    assert _admit(ledger, 3, 8000, 10000, 3.0, start_of=_all_alive_but_two)


@pytest.mark.small
def test_an_edge_alone_is_admitted_whatever_its_peak():
    ledger: dict = {}
    assert _admit(ledger, 1, 50000, 4000, 0.0)


@pytest.mark.small
def test_a_light_edge_passes_a_waiting_heavy_head_inside_the_backfill_window():
    ledger = _ledger_with_a_heavy_head_waiting()
    assert _admit(ledger, 4, 500, 10000, 1.0)


@pytest.mark.small
def test_a_light_edge_is_refused_behind_a_heavy_head_that_waited_past_the_backfill_window():
    ledger = _ledger_with_a_heavy_head_waiting()
    late = build_gate.K_BACKFILL_WINDOW + 1.0
    assert not _admit(ledger, 5, 500, 10000, late)


@pytest.mark.small
def test_nothing_is_admitted_beside_running_work_when_free_memory_is_under_the_reserve():
    ledger: dict = {}
    _admit(ledger, 2, 500, 10000, 0.0)
    assert not _admit(ledger, 3, 500, memory_reading.K_RESERVE_MB - 1, 0.0)


@pytest.mark.small
@pytest.mark.parametrize(("command", "expected"), [
    (["clang++", "-fsycl", "-o", "a.obj", "-c", r"D:\Src\A.cpp"], ("device_compile", "d:/src/a.cpp")),
    (["clang++", "-O0", "-o", "a.obj", "-c", "a.cpp"], ("host_compile", "a.cpp -O0")),
    (["lld-link", "/out:bin\\T.exe", "a.obj"], ("host_link", "bin/t.exe")),
    (["clang++", "-fsycl", "a.obj", "-o", "t.exe"], ("device_link", "t.exe")),
])
def test_edges_are_told_apart_and_keyed_by_source_or_output(command, expected):
    assert build_gate.edge_of(command) == expected


@pytest.mark.small
def test_memory_a_running_edge_holds_already_is_not_asked_for_again():
    ledger: dict = {}
    _admit(ledger, 2, 6000, 10000, 0.0)
    free = memory_reading.K_RESERVE_MB + 1500
    assert _admit(ledger, 3, 1000, free, 1.0, held_by=lambda pid: HeldMemory(5800, 5800))


@pytest.mark.small
def test_an_edge_waits_beside_one_that_went_over_its_reservation():
    ledger: dict = {}
    _admit(ledger, 2, 500, 10000, 0.0)
    free = memory_reading.K_RESERVE_MB + 1500
    assert not _admit(ledger, 3, 1000, free, 1.0, held_by=lambda pid: HeldMemory(4000, 4000))


@pytest.mark.small
def test_a_waiting_edge_is_judged_by_its_latest_forecast():
    ledger = _busy_ledger()
    _admit(ledger, 3, 8000, 10000, 1.0)
    assert _admit(ledger, 3, 400, 10000, 2.0)


@pytest.mark.medium
def test_a_gated_command_returns_its_code_and_leaves_the_ledger_empty(tmp_path):
    state = tmp_path / "gate"
    code = build_gate.main(["gate", str(state), "--", sys.executable, "-c", "raise SystemExit(3)"])
    ledger = build_gate.read_state(state / build_gate.K_LEDGER, {})
    assert (code, ledger["running"], ledger["queue"]) == (3, {}, [])


@pytest.mark.medium
@pytest.mark.skipif(sys.platform != "win32", reason="the peak of a job object is read on Windows")
def test_a_gated_command_records_a_peak(tmp_path):
    state = tmp_path / "gate"
    build_gate.main(["gate", str(state), "--", sys.executable, "-c", "raise SystemExit(0)"])
    assert build_gate.read_peaks(state).largest("host_compile") > 0


@pytest.mark.small
def test_memory_freed_by_another_program_during_the_build_is_used():
    ledger: dict = {}
    _admit(ledger, 2, 2000, 4000, 0.0)
    _admit(ledger, 3, 2000, 4000, 0.0)
    assert _admit(ledger, 3, 2000, 12000, 1.0)


@pytest.mark.medium
@pytest.mark.parametrize("name", [build_gate.K_LEDGER, build_gate.K_PEAKS])
def test_a_gated_command_outlasts_a_program_that_reads_the_state_for_a_moment(tmp_path, name):
    state = tmp_path / "gate"
    state.mkdir()
    (state / name).write_text("{}", encoding="utf-8")
    reader = (state / name).open(encoding="utf-8")
    threading.Timer(0.5, reader.close).start()
    assert build_gate.main(["gate", str(state), "--", sys.executable, "-c", "raise SystemExit(3)"]) == 3


@pytest.mark.medium
def test_a_stopped_gate_fails_the_edge_without_running_it(tmp_path):
    state = tmp_path / "gate"
    state.mkdir()
    (state / build_gate.K_STOP).touch()
    marker = tmp_path / "ran"
    code = build_gate.main(["gate", str(state), "--", sys.executable, "-c",
                            f"open(r'{marker}', 'w').close()"])
    assert code == 1 and not marker.exists()


@pytest.mark.small
def test_a_cache_setting_the_environment_makes_is_kept():
    _, env = build_gate.cached(["clang++", "-c", "a.cpp"], "host_compile", K_CCACHE, K_STATE,
                               environ={"CCACHE_DIR": "D:/ci/ccache"})
    assert env["CCACHE_DIR"] == "D:/ci/ccache" and env["CCACHE_COMPILERCHECK"] == "content"


@pytest.mark.small
def test_a_host_compile_runs_through_the_compiler_cache_beside_the_state_folder():
    host = ["clang++", "-c", "a.cpp"]
    command, env = build_gate.cached(host, "host_compile", K_CCACHE, K_STATE, environ={})
    assert command == ["ccache", *host]
    assert env["CCACHE_DIR"] == str(K_STATE.parent / "ccache") and env["CCACHE_COMPILERCHECK"] == "content"


@pytest.mark.small
def test_a_driver_takes_the_cache_by_its_option_and_for_host_compiles_alone():
    """A cache that is given the driver's own line would take the driver for a compiler."""
    line = ["driver", "--front-end", "clang++", "--launch", "clang++", "-c", "a.cpp"]
    cache = build_gate.CompilerCache("ccache", device=True, option="--behind")
    command, env = build_gate.cached(line, "host_compile", cache, K_STATE, environ={})
    assert command == ["driver", "--behind", "ccache", *line[1:]] and env is not None
    assert build_gate.cached(line, "device_compile", cache, K_STATE, environ={}) == (line, None)


@pytest.mark.small
@pytest.mark.parametrize("kind", ["device_compile", "host_link", "device_link"])
def test_only_a_host_compile_runs_through_the_compiler_cache(kind):
    """Checks a device object never comes from the cache, where a stale one loses its kernels."""
    host = ["clang++", "-c", "a.cpp"]
    assert build_gate.cached(host, kind, K_CCACHE, K_STATE, environ={}) == (host, None)


@pytest.mark.small
def test_opt_in_device_cache_caches_device_compiles_but_never_links():
    device = ["clang++", "-fsycl", "-c", "a.cpp"]
    cache = build_gate.CompilerCache("ccache", device=True)
    command, env = build_gate.cached(device, "device_compile", cache, K_STATE, environ={})
    assert command == ["ccache", *device] and env is not None
    assert build_gate.cached(device, "device_link", cache, K_STATE, environ={}) == (device, None)


@pytest.mark.small
def test_no_cache_leaves_the_command_alone():
    host = ["clang++", "-c", "a.cpp"]
    assert build_gate.cached(host, "host_compile", build_gate.CompilerCache(), K_STATE,
                             environ={}) == (host, None)


@pytest.mark.small
@pytest.mark.parametrize("words, cache", [
    ([], build_gate.CompilerCache()),
    (["--cache", "ccache"], build_gate.CompilerCache("ccache")),
    (["--cache", "ccache", "--cache-device"], build_gate.CompilerCache("ccache", device=True)),
    (["--cache-option", "--behind", "--cache", "ccache"],
     build_gate.CompilerCache("ccache", option="--behind")),
])
def test_the_words_before_the_command_state_its_cache(words, cache):
    command = ["clang++", "-c", "a.cpp"]
    parsed = build_gate.parse_command_line(["gate", "s", *words, "--", *command])
    assert parsed == (Path("s"), command, cache)


@pytest.mark.small
def test_a_command_line_without_a_command_is_refused_with_the_usage(capsys):
    assert build_gate.main(["gate", "s", "--cache"]) == 2
    assert "usage: build_gate.py" in capsys.readouterr().err


@pytest.mark.small
@pytest.mark.parametrize(("kind", "key", "requested", "expected"), [
    ("device_compile", "d:/src/a.cpp", {"d:/src/a.cpp", "b.cpp"}, True),
    ("host_compile", "b.cpp -O0", {"d:/src/a.cpp", "b.cpp"}, True),
    ("host_compile", "c.cpp -O0", {"d:/src/a.cpp", "b.cpp"}, False),
    ("host_link", "b.cpp", {"d:/src/a.cpp", "b.cpp"}, False),
    ("host_compile", "b.cpp", set(), False),
])
def test_only_a_compile_of_a_requested_unit_is_traced(kind, key, requested, expected):
    assert build_gate.wants_time_trace(kind, key, requested) is expected


@pytest.mark.medium
def test_a_requested_compile_runs_with_the_time_trace_flag_and_skips_the_cache(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    runner = RecordingRunner(RecordingConsole())
    build_gate.run(tmp_path / "gate", ["clang++", "-O0", "-o", "a.obj", "-c", "a.cpp"],
                   cache=K_CCACHE, requested={build_gate.trace_key(tmp_path / "a.obj")},
                   runner=runner)
    assert [c.argv for c in runner.commands] == [
        ("clang++", "-O0", "-o", "a.obj", "-c", "a.cpp", "-ftime-trace")]


@pytest.mark.medium
def test_a_compile_not_requested_runs_through_the_cache_without_the_time_trace_flag(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    runner = RecordingRunner(RecordingConsole())
    build_gate.run(tmp_path / "gate", ["clang++", "-O0", "-o", "b.obj", "-c", "b.cpp"],
                   cache=K_CCACHE, requested={build_gate.trace_key(tmp_path / "a.obj")},
                   runner=runner)
    assert [c.argv for c in runner.commands] == [
        ("ccache", "clang++", "-O0", "-o", "b.obj", "-c", "b.cpp")]


@pytest.mark.medium
def test_a_request_for_one_tree_does_not_trace_the_same_object_path_in_another(tmp_path, monkeypatch):
    (tmp_path / "release").mkdir()
    monkeypatch.chdir(tmp_path / "release")
    runner = RecordingRunner(RecordingConsole())
    build_gate.run(tmp_path / "gate", ["clang++", "-O0", "-o", "a.obj", "-c", "a.cpp"],
                   requested={build_gate.trace_key(tmp_path / "debug" / "a.obj")}, runner=runner)
    assert [c.argv for c in runner.commands] == [("clang++", "-O0", "-o", "a.obj", "-c", "a.cpp")]


@pytest.mark.small
@pytest.mark.parametrize("name", [
    b"??$parallel_for@V<lambda_1>@@@handler@_V1@sycl@@QEAAXV?$range@$00@12@@Z",
    b"??$single_task@VKernel@@V<lambda_2>@@@handler@_V1@sycl@@QEAAXV<lambda_2>@@@Z",
    b"_ZN4sycl3_V17handler12parallel_forI6KernelLi1EZ4stepvEUlNS0_4itemILi1ELb1EEEE_EEvNS0_5rangeIXT0_EEET1_",
])
def test_a_host_object_that_instantiates_a_kernel_submission_is_found(name):
    assert build_gate.kernel_submission_of(b"\x00junk\x00" + name + b"\x00tail")


@pytest.mark.small
def test_a_host_object_without_one_passes():
    data = b"\x00?submit_impl@queue@_V1@sycl@@\x00?host_task@handler@_V1@sycl@@\x00"
    assert build_gate.kernel_submission_of(data) == ""


@pytest.mark.medium
def test_a_missing_object_passes(tmp_path):
    assert build_gate.kernel_submission_in(tmp_path / "missing.obj") == ""


K_ITANIUM_SINGLE_TASK = b"_ZN4sycl3_V17handler11single_taskI6KernelZ4stepvEUlvE_EEvT0_"

K_COFF_SUBMISSION = b"??$single_task@VKernel@@V<lambda_2>@@@handler@_V1@sycl@@QEAAXV<lambda_2>@@@Z"


def _elf_object(symbol: bytes, shndx: int, debug: bytes = b"") -> bytes:
    """Returns an ELF64 object whose symbol table holds *symbol* in section *shndx*."""
    strtab = b"\x00" + symbol + b"\x00"
    symtab = bytes(24) + struct.pack("<IBBHQQ", 1, 0x12, 0, shndx, 0, 0)
    blobs = [strtab, symtab, debug]
    offset = 64
    headers = [bytes(64)]
    for kind, blob, link, entsize in ((3, strtab, 0, 0), (2, symtab, 1, 24), (1, debug, 0, 0)):
        headers.append(struct.pack("<IIQQQQIIQQ", 0, kind, 0, 0, offset, len(blob), link, 0, 1,
                                   entsize))
        offset += len(blob)
    ident = b"\x7fELF\x02\x01\x01" + bytes(9)
    head = ident + struct.pack("<HHIQQQIHHHHHH", 1, 62, 1, 0, 0, offset, 0, 64, 0, 0, 64, 4, 0)
    return head + b"".join(blobs) + b"".join(headers)


def _coff_object(symbol: bytes, section: int) -> bytes:
    """Returns an AMD64 COFF object whose one symbol names *symbol* in *section*."""
    record = struct.pack("<IIIhHBB", 0, 4, 0, section, 0x20, 2, 0)
    strings = struct.pack("<I", 4 + len(symbol) + 1) + symbol + b"\x00"
    return struct.pack("<HHIIIHH", 0x8664, 0, 0, 20, 1, 0, 0) + record + strings


@pytest.mark.small
def test_an_elf_object_that_defines_a_kernel_submission_is_found():
    data = _elf_object(K_ITANIUM_SINGLE_TASK, shndx=2)
    assert build_gate.defined_symbols(data) == [K_ITANIUM_SINGLE_TASK]


@pytest.mark.small
def test_an_elf_object_whose_debug_information_names_a_submission_passes():
    data = _elf_object(b"_Z4stepv", shndx=2, debug=K_ITANIUM_SINGLE_TASK + b"\x00")
    assert build_gate.defined_symbols(data) == [b"_Z4stepv"]


@pytest.mark.small
def test_an_elf_object_that_only_references_a_submission_passes():
    data = _elf_object(K_ITANIUM_SINGLE_TASK, shndx=0)
    assert build_gate.defined_symbols(data) == []


@pytest.mark.small
def test_a_coff_object_that_defines_a_submission_is_found():
    data = _coff_object(K_COFF_SUBMISSION, section=1)
    assert build_gate.defined_symbols(data) == [K_COFF_SUBMISSION]


@pytest.mark.small
def test_a_coff_object_that_only_references_a_submission_passes():
    data = _coff_object(K_COFF_SUBMISSION, section=0)
    assert build_gate.defined_symbols(data) == []


@pytest.mark.medium
def test_a_host_compile_that_instantiates_a_kernel_fails_and_loses_its_object(tmp_path):
    state = tmp_path / "gate"
    obj = tmp_path / "a.obj"
    writer = (f"open(r'{obj}', 'wb').write(b'??$parallel_for@V<l>@@@handler@_V1@sycl@@Q')")
    code = build_gate.main(["gate", str(state), "--", sys.executable, "-c", writer,
                            "-o", str(obj), "-c", "a.cpp"])
    assert code == 1 and not obj.exists()
