# test_process_start.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""A process is told from a later one with its number by when it started."""

from __future__ import annotations

import os
import subprocess
import sys

import pytest

from sushicore.process_start import start_of, start_under_proc

pytestmark = pytest.mark.medium


def test_a_running_process_gives_the_same_start_each_time():
    assert start_of(os.getpid()) is not None and start_of(os.getpid()) == start_of(os.getpid())


def test_an_ended_process_has_no_start():
    child = subprocess.Popen([sys.executable, "-c", ""])
    child.wait()
    assert start_of(child.pid) is None


@pytest.mark.parametrize(("state", "expected"), [("S", 4242), ("Z", None)])
def test_the_start_is_read_past_a_program_name_with_spaces_and_brackets(tmp_path, state, expected):
    (tmp_path / "7").mkdir()
    fields = " ".join([state, *("0" for _ in range(18)), "4242", "1", "2"])
    (tmp_path / "7" / "stat").write_text(f"7 (a) b (c) {fields}\n", encoding="utf-8")
    assert start_under_proc(7, tmp_path) == expected


def test_a_number_no_process_has_gives_no_start(tmp_path):
    assert start_under_proc(7, tmp_path) is None
