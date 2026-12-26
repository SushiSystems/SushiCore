# test_opencl_gpu.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests listing the GPUs the OpenCL drivers report."""

from __future__ import annotations

import pytest

from sushicore.console_memory import RecordingConsole
from sushicore.proc_memory import RecordingRunner
from sushicore.provision.gpu.opencl_gpu import K_PROGRAM, OpenClGpu, read_opencl_gpus

pytestmark = pytest.mark.small


class _Program(RecordingRunner):
    """Answers every capture with one exit code and one output."""

    def __init__(self, code: int, output: str) -> None:
        """Keeps the answer."""
        super().__init__(RecordingConsole())
        self._answer = (code, output, "")
        self.asked: list[list[str]] = []

    def capture(self, cmd, cwd=None, env=None, timeout=None, **options):
        """Records the command and returns the answer."""
        self.asked.append(cmd)
        return self._answer


def test_each_line_of_the_program_is_a_gpu():
    """Leaves out what a driver prints between the lines, and a line that is not whole."""
    program = _Program(0, '{"name": "RTX 3080 Ti", "compute_units": 80}\ndriver note\n'
                          '{"name": "gfx1036", "compute_units": 1}\n{"name": "half"}\n{"na')

    assert read_opencl_gpus(program) == (OpenClGpu("RTX 3080 Ti", 80), OpenClGpu("gfx1036", 1))
    assert program.asked[0][1:] == ["-m", K_PROGRAM]


def test_everything_a_line_states_is_kept():
    """Reads the line the program prints for a GPU inside a processor."""
    program = _Program(0, '{"name": "gfx1036", "compute_units": 1, "platform": 1, "vendor_id": 4098,'
                          ' "board_name": "AMD Radeon(TM) Graphics", "memory_bytes": 1024,'
                          ' "shares_memory": true, "pci": "0000:11:00.0"}\n')

    assert read_opencl_gpus(program) == (OpenClGpu(
        "gfx1036", 1, 1, 0x1002, "AMD Radeon(TM) Graphics", 1024, True, "0000:11:00.0"),)


def test_a_driver_that_ends_the_program_costs_only_what_it_did_not_print():
    """Keeps the GPUs listed before the fault."""
    program = _Program(-1073740791, '{"name": "gfx1100", "compute_units": 96}\n')

    assert read_opencl_gpus(program) == (OpenClGpu("gfx1100", 96),)
