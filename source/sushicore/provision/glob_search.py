# glob_search.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds a tool by glob pattern or by a list of candidate paths, and names the well-known patterns."""

from __future__ import annotations

import glob
from pathlib import Path

K_RC_GLOBS = [
    r"C:/Program Files (x86)/Windows Kits/10/bin/*/x64/rc.exe",
    r"C:/Program Files/Windows Kits/10/bin/*/x64/rc.exe",
]
# The apt CUDA toolkit does not add itself to PATH, so its well-known install locations are checked directly.
K_NVCC_GLOBS_LINUX = [
    "/usr/local/cuda/bin/nvcc",
    "/usr/local/cuda-*/bin/nvcc",
]


def first_glob_match(patterns: list[str]) -> str:
    """Return the last (highest-sorting) match among *patterns*, or ''."""
    for pat in patterns:
        hits = sorted(glob.glob(pat))
        if hits:
            return hits[-1]  # latest version when sorted
    return ""


def first_existing(paths: list[str]) -> str:
    """Return the first path in *paths* that exists, or ''."""
    for p in paths:
        if Path(p).exists():
            return p
    return ""
