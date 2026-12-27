# test_opencl_processors.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests listing the processors the OpenCL drivers report."""

from __future__ import annotations

import pytest

from sushicore.console_memory import RecordingConsole
from sushicore.proc_memory import RecordingRunner
from sushicore.provision.gpu.opencl_gpu import K_PROGRAM
from sushicore.provision.opencl_processors import OpenClProcessor, read_opencl_processors

pytestmark = pytest.mark.small


class _Program(RecordingRunner):
    """Answers every capture with one exit code and one output."""

    def __init__(self, code: int, output: str) -> None:
        """Keep the answer."""
        super().__init__(RecordingConsole())
        self._answer = (code, output, "")
        self.asked: list[list[str]] = []

    def capture(self, cmd, cwd=None, env=None, timeout=None, **options):
        """Record the command and return the answer."""
        self.asked.append(cmd)
        return self._answer


def test_each_whole_line_of_the_program_is_a_processor():
    """Leaves out what a driver prints between the lines, and a line without its driver."""
    program = _Program(0, '{"name": "Ryzen", "driver": "Intel(R) OpenCL", "version": "2026.21"}\n'
                          'driver note\n{"name": "half"}\n{"na')

    assert read_opencl_processors(program) == (
        OpenClProcessor("Ryzen", "Intel(R) OpenCL", "2026.21"),)
    assert program.asked[0][1:] == ["-m", K_PROGRAM, "processors"]


def test_a_machine_without_an_opencl_library_has_none():
    """Takes the exit code of the program for no driver, and raises nothing."""
    assert read_opencl_processors(_Program(1, "")) == ()
