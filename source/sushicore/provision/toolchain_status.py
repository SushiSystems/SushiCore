# toolchain_status.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads which SYCL toolchains a machine holds, one row per toolchain of the table."""

from __future__ import annotations

import os
import shutil
from typing import Callable

from .config import ProvisionConfig
from .dependency_home import DependencyHome
from .glob_search import K_NVCC_GLOBS_LINUX, first_glob_match
from .home import search_roots
from .probe import binary_works
from .target import target_of
from .toolchains.registry import DEFAULT_REGISTRY, ToolchainRegistry
from .toolchains.toolchain_search import ToolchainSearch

#: The row of the NVIDIA toolkit, which the GPU stage installs.
K_CUDA_ROW = "cuda"
K_CUDA_LABEL = "NVIDIA CUDA toolkit (nvcc)"
#: The maker whose GPUs that toolkit serves.
K_CUDA_MAKER = "nvidia"


def _detail(label: str, path: str) -> str:
    """Return the text of a row; *path* is escaped, since rich reads square brackets as markup."""
    from rich.markup import escape

    return f"{label} -> {escape(path)}" if path else label


def _find_nvcc(cfg: ProvisionConfig) -> str:
    """Return the nvcc of CUDA_PATH, of PATH or of the known install folders, or ''."""
    target = target_of(cfg)
    cuda_path = os.environ.get("CUDA_PATH", "")
    named = os.path.join(cuda_path, "bin", target.nvcc_executable) if cuda_path else ""
    if named and os.path.isfile(named):
        return named
    return (shutil.which("nvcc")
            or (first_glob_match(K_NVCC_GLOBS_LINUX) if target.searches_system_prefixes else ""))


def toolchain_status(cfg: ProvisionConfig, gpu: bool, *, home: DependencyHome | None = None,
                     registry: ToolchainRegistry = DEFAULT_REGISTRY,
                     runs: Callable[[str], bool] = binary_works) -> list[tuple[str, bool, str]]:
    """Return one ``(name, present, detail)`` row per SYCL toolchain (and CUDA if *gpu*).

    A toolchain is present when every file a build needs is there and its compiler starts.

    Args:
        home: The home whose roots are searched; the default home when ``None``.
        registry: The toolchains to look for.
        runs: Tells whether a compiler starts and answers.
    """
    search = ToolchainSearch(cfg, search_roots(home=home))
    rows = []
    for row in registry.rows():
        program = row.building.program(search)
        present = bool(program) and row.building.is_installed(search) and runs(program)
        rows.append((row.name, present,
                     _detail(row.building.description, program if present else "")))
    if gpu:
        nvcc = _find_nvcc(cfg)
        present = bool(nvcc) and runs(nvcc)
        rows.append((K_CUDA_ROW, present, _detail(K_CUDA_LABEL, nvcc if present else "")))
    return rows


def toolchain_presence(cfg: ProvisionConfig, *, home: DependencyHome | None = None,
                       registry: ToolchainRegistry = DEFAULT_REGISTRY) -> dict[str, bool]:
    """Return each SYCL toolchain's name mapped to whether this machine holds it.

    Args:
        home: The home whose roots are searched; the default home when ``None``.
    """
    return {name: present
            for name, present, _text in toolchain_status(cfg, False, home=home, registry=registry)}


def active_sycl_compiler(cfg: ProvisionConfig, *, home: DependencyHome | None = None,
                         registry: ToolchainRegistry = DEFAULT_REGISTRY,
                         runs: Callable[[str], bool] = binary_works) -> tuple[str | None, str]:
    """Return (toolchain, compiler path) of the SYCL compiler that starts, or (None, '').

    The toolchain the settings choose comes first, then the others in the order of the table.

    Args:
        home: The home whose roots are searched; the default home when ``None``.
    """
    search = ToolchainSearch(cfg, search_roots(home=home))
    for row in sorted(registry.rows(), key=lambda row: row.name != cfg.toolchain):
        program = row.building.program(search)
        if program and runs(program):
            return (row.name, program)
    return (None, "")
