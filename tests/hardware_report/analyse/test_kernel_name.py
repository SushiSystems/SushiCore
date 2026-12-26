# test_kernel_name.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the name a kernel has in every view."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.analyse.kernel_name import KernelName

pytestmark = pytest.mark.small


def test_two_programs_with_one_operation_name_two_kernels():
    """Keeps the exponential of `elementwise` apart from the distribution of `random`."""
    names = [KernelName(program, "exp", "FLOAT32") for program in ("elementwise", "random")]
    assert [str(name) for name in names] == ["exp FLOAT32 (elementwise)", "exp FLOAT32 (random)"]
