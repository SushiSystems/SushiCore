# test_amd_opencl_hardware.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests reading the AMD cards from their OpenCL names."""

from __future__ import annotations

import pytest

from sushicore.provision.gpu.amd_hardware import AmdHardware
from sushicore.provision.gpu.amd_opencl_hardware import query_opencl_hardware
from sushicore.provision.gpu.opencl_gpu import OpenClGpu

pytestmark = pytest.mark.small


@pytest.mark.parametrize(("gpus", "hardware"), [
    ((OpenClGpu("gfx1036", 1), OpenClGpu("gfx1100", 96)), AmdHardware(("gfx1100", "gfx1036"))),
    ((OpenClGpu("RTX 3080 Ti", 80), OpenClGpu("gfx90a:sramecc+:xnack-", 104)),
     AmdHardware(("gfx90a",))),
    ((OpenClGpu("Intel(R) Arc(TM) A770 Graphics", 512),), None),
], ids=["strongest first", "a mode after the name", "no AMD card"])
def test_the_amd_cards_are_those_named_by_an_isa(gpus, hardware):
    """Reads the ISA AMD's driver gives in place of a product name."""
    assert query_opencl_hardware(lambda: gpus) == hardware
