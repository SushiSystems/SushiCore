# test_gpu_vendor.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for how the GPU vendor is named from display adapters."""

from __future__ import annotations

import pytest

from sushicore.provision import gpu_vendor


@pytest.mark.small
def test_an_intel_arc_a_series_line_is_discrete_not_integrated():
    """Check that an Intel Arc A-series adapter is not reported as integrated."""
    assert gpu_vendor.is_integrated_adapter("Intel(R) Arc(TM) A770 Graphics") is False
