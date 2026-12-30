# test_nvidia_licence.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The licence of NVIDIA's downloads is asked for once, whoever downloads."""

from __future__ import annotations

import pytest

from sushicore.provision.gpu.registry import DEFAULT_REGISTRY
from sushicore.provision.nvidia_licence import K_CUDA_LICENCE

pytestmark = pytest.mark.small


def test_the_toolkit_asks_for_the_licence_the_tools_of_sushisycl_ask_for():
    """Check that a run which needs both shows the user one licence and not two."""
    cuda = next(spec for spec in DEFAULT_REGISTRY.all() if spec.vendor == "cuda")
    assert cuda.licence == K_CUDA_LICENCE
