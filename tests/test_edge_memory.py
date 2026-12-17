# test_edge_memory.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""What an edge holds is read from outside it, in the figure its peak is recorded in."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from sushicore.edge_memory import HeldMemory, held_by, held_by_children

K_TAKEN_MB = 64

K_EDGE = (
    "import sys; from sushicore.edge_memory import PeakMeter; meter = PeakMeter();"
    f" block = bytearray({K_TAKEN_MB} << 20); print('ready', flush=True); sys.stdin.readline();"
    " del block; print('freed', flush=True); sys.stdin.readline(); print(meter.peak_mb(), flush=True)"
)


@pytest.fixture
def edge():
    """Yields a process that measures itself, holds K_TAKEN_MB, and goes a step on at each line it reads."""
    child = subprocess.Popen([sys.executable, "-c", K_EDGE], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, text=True)
    child.stdout.readline()
    yield child
    child.communicate("\n\n")


def _advance(edge: subprocess.Popen) -> str:
    """Lets *edge* take its next step and returns the line it prints."""
    edge.stdin.write("\n")
    edge.stdin.flush()
    return edge.stdout.readline()


@pytest.mark.medium
@pytest.mark.skipif(sys.platform != "win32", reason="the job object of an edge is opened on Windows")
def test_the_memory_an_edge_holds_is_read_from_another_process(edge):
    assert held_by(edge.pid).now >= K_TAKEN_MB


@pytest.mark.medium
@pytest.mark.skipif(sys.platform != "win32", reason="the job object of an edge is opened on Windows")
def test_memory_an_edge_gave_back_stays_in_its_peak_only(edge):
    _advance(edge)
    held = held_by(edge.pid)
    assert held.peak >= K_TAKEN_MB and held.peak - held.now >= K_TAKEN_MB - 1


@pytest.mark.medium
@pytest.mark.skipif(sys.platform != "win32", reason="the job object of an edge is opened on Windows")
def test_the_peak_read_from_outside_is_the_one_the_edge_records(edge):
    _advance(edge)
    seen = held_by(edge.pid).peak
    assert int(_advance(edge)) == pytest.approx(seen, abs=2)


@pytest.mark.medium
def test_nothing_is_said_of_a_process_that_is_no_edge():
    """Asks for a process id no system gives out."""
    assert held_by(2**22 + 1) is None


def _process(proc: Path, pid: int, children: str, status: str) -> None:
    """Writes what a Linux /proc folder says of the process *pid* under *proc*."""
    listing = proc / str(pid) / "task" / str(pid)
    listing.mkdir(parents=True)
    (listing / "children").write_text(children, encoding="ascii")
    (proc / str(pid) / "status").write_text(status, encoding="ascii")


@pytest.mark.medium
def test_on_linux_an_edge_holds_the_largest_resident_set_among_its_descendants(tmp_path):
    _process(tmp_path, 10, "11 ", "Name:\tpython\nVmHWM:\t  9999999 kB\nVmRSS:\t  9999999 kB\n")
    _process(tmp_path, 11, "12 13 ", "Name:\tninja\nVmHWM:\t  20480 kB\nVmRSS:\t  10240 kB\n")
    _process(tmp_path, 12, "", "Name:\tclang\nVmHWM:\t  921600 kB\nVmRSS:\t  102400 kB\n")
    _process(tmp_path, 13, "", "Name:\tptxas\nVmHWM:\t  307200 kB\nVmRSS:\t  307200 kB\n")
    assert held_by_children(10, tmp_path) == HeldMemory(now=300, peak=900)


@pytest.mark.medium
def test_on_linux_nothing_is_said_of_an_edge_whose_children_have_ended(tmp_path):
    _process(tmp_path, 10, "11 ", "Name:\tpython\n")
    assert held_by_children(10, tmp_path) is None
