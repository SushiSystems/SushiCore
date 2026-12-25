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

from sushicore.console_memory import RecordingConsole
from sushicore.proc import K_TIMEOUT_EXIT_CODE, Runner
from sushicore.process_start import start_of
from sushicore.process_tree import ProcessTree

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


def test_a_run_stopped_at_its_timeout_takes_its_children_along(tmp_path):
    """The program alone was killed, so the workers a distributed test had started ran on."""
    runner = Runner(RecordingConsole(), "st")
    code = runner.run(_parent(tmp_path / "pid", 60), None, timeout=2.0)
    assert code == K_TIMEOUT_EXIT_CODE and _ends(_child_of(tmp_path / "pid"))
