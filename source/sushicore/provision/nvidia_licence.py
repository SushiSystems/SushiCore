# nvidia_licence.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Names the licence of NVIDIA's CUDA downloads, which the toolkit and SushiSYCL's tools share."""

from __future__ import annotations

from .licence_consent import Licence

K_CUDA_LICENCE = Licence(
    "NVIDIA CUDA Toolkit End User License Agreement",
    "https://docs.nvidia.com/cuda/eula/index.html",
)
