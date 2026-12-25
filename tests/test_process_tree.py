# test_process_tree.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""No process a command started outlives the block that ran it."""

from __future__ import annotations

import subprocess
import sys
import time

import pytest

from sushicore import proc
from sushicore.console_memory import RecordingConsole
from sushicore.proc import K_TIMEOUT_EXIT_CODE, Runner
from sushicore.process_start import start_of
from sushicore.process_tree import K_MARKER, ProcessTree, marked_processes

pytestmark = pytest.mark.medium

#: A process that starts another, writes its number to a file, and then ends or waits for ever.
K_PARENT = ("import subprocess, sys, time;"
            " child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']);"
            " open(sys.argv[1], 'w').write(str(child.pid)); time.sleep(float(sys.argv[2]))")


def _parent(note, seconds: float) -> list[str]:
    """Returns the command of a parent that writes its child's number to *note* and lives *seconds*."""
    return [sys.executable, "-c", K_PARENT, str(note), str(seconds)]


def _child_of(note) -> int:
    """Waits until *note* holds the child's number and returns it."""
    while not (note.exists() and note.read_text(encoding="utf-8")):
        time.sleep(0.01)
    return int(note.read_text(encoding="utf-8"))


def _ends(pid: int) -> bool:
    """Returns whether process *pid* is gone within two seconds."""
    give_up = time.monotonic() + 2.0
    while start_of(pid) is not None:
        if time.monotonic() > give_up:
            return False
        time.sleep(0.01)
    return True


def test_a_command_gives_its_exit_code():
    with ProcessTree([sys.executable, "-c", "raise SystemExit(3)"]) as process:
        assert process.wait(10) == 3


def test_a_child_left_behind_by_an_ended_command_is_ended(tmp_path):
    with ProcessTree(_parent(tmp_path / "pid", 0)) as process:
        process.wait(10)
    assert _ends(_child_of(tmp_path / "pid"))


def test_leaving_the_block_early_ends_the_command_and_its_child(tmp_path):
    with pytest.raises(KeyboardInterrupt), ProcessTree(_parent(tmp_path / "pid", 60)) as process:
        child = _child_of(tmp_path / "pid")
        raise KeyboardInterrupt
    assert _ends(child) and process.returncode is not None


@pytest.mark.skipif(sys.platform != "win32", reason="a job object ends with its owner on Windows")
def test_killing_the_owner_ends_the_command_and_its_child(tmp_path):
    owner = subprocess.Popen([sys.executable, "-c", (
        "import sys; from sushicore.process_tree import ProcessTree\n"
        "with ProcessTree(sys.argv[1:]) as process: process.wait()"), *_parent(tmp_path / "pid", 60)])
    child = _child_of(tmp_path / "pid")
    owner.kill()
    owner.wait()
    assert _ends(child)


def test_a_tree_inside_a_tree_ends_with_the_outer_one(tmp_path):
    inner = [sys.executable, "-c", (
        "import sys; from sushicore.process_tree import ProcessTree\n"
        "with ProcessTree(sys.argv[1:]) as process: process.wait()"), *_parent(tmp_path / "pid", 60)]
    with ProcessTree(inner):
        child = _child_of(tmp_path / "pid")
    assert _ends(child)


def test_the_processes_of_a_tree_are_found_by_the_value_they_inherit(tmp_path):
    for pid, variables in (("7", f"A=1\0{K_MARKER}=outer:inner\0"), ("8", f"{K_MARKER}=other\0"), ("self", "")):
        (tmp_path / pid).mkdir()
        (tmp_path / pid / "environ").write_text(variables, encoding="utf-8")
    assert (marked_processes("outer", tmp_path), marked_processes("inner", tmp_path)) == ([7], [7])


def test_a_capture_stopped_at_its_timeout_returns_though_a_child_held_the_pipe(tmp_path):
    """The child kept the pipe open, so the capture waited for the child's end."""
    started = time.monotonic()
    code, _, _ = Runner(RecordingConsole(), "st").capture(_parent(tmp_path / "pid", 60), timeout=1.0)
    assert code == K_TIMEOUT_EXIT_CODE and time.monotonic() - started < 8.0


@pytest.mark.skipif(sys.platform == "win32", reason="no process leaves its job on Windows")
def test_a_capture_returns_though_a_process_that_got_away_holds_the_pipe(monkeypatch):
    monkeypatch.setattr(proc, "K_DRAIN_SECONDS", 0.2)
    started = time.monotonic()
    code, stdout, _ = Runner(RecordingConsole(), "st").capture(
        ["sh", "-c", "echo said; env -i sleep 5; true"], timeout=0.5)
    assert (code, stdout) == (K_TIMEOUT_EXIT_CODE, "said\n") and time.monotonic() - started < 4.0


def test_a_run_stopped_at_its_timeout_takes_its_children_along(tmp_path):
    """The program alone was killed, so the workers a distributed test had started ran on."""
    runner = Runner(RecordingConsole(), "st")
    code = runner.run(_parent(tmp_path / "pid", 60), None, timeout=2.0)
    assert code == K_TIMEOUT_EXIT_CODE and _ends(_child_of(tmp_path / "pid"))
