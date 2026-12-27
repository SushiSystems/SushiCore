# test_opencl_processor_program.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the program that lists the processors of the OpenCL drivers."""

from __future__ import annotations

import pytest

from sushicore.provision.opencl_processor_program import list_processors

from .opencl_fakes import K_CPU, OpenClDouble

pytestmark = pytest.mark.small

#: The numbers the OpenCL headers give the name of a device and the version of its driver.
K_NAME, K_DRIVER = 0x102B, 0x102D


def test_the_processor_is_listed_with_each_driver_that_runs_on_it():
    """Asks for processors alone, and goes on past a driver of GPUs."""
    ryzen = {K_NAME: b"Ryzen\0", K_DRIVER: b"2026.21\0"}
    library = OpenClDouble([[], [ryzen]], K_CPU)
    assert list(list_processors(library)) == [
        {"name": "Ryzen", "driver": "platform 2", "version": "2026.21"}]
