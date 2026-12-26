# rocm_toolkit.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads which AMD cards a ROCm toolkit on the disk builds kernels for."""

from __future__ import annotations

from pathlib import Path

#: Where the releases of ROCm keep the device libraries, below their root.
K_BITCODE_FOLDERS = (
    "amdgcn/bitcode", "lib/llvm/amdgcn/bitcode", "lib/llvm/lib/clang/*/lib/amdgcn/bitcode",
)

#: What the name of the library of one ISA starts with; ``1036`` follows for ``gfx1036``.
K_ISA_LIBRARY = "oclc_isa_version_"


def built_targets(root: Path) -> frozenset[str]:
    """Return each ISA the toolkit at *root* has a device library for, such as ``gfx1036``."""
    return frozenset(f"gfx{path.stem.removeprefix(K_ISA_LIBRARY)}" for folder in K_BITCODE_FOLDERS
                     for path in root.glob(f"{folder}/{K_ISA_LIBRARY}*.bc"))
