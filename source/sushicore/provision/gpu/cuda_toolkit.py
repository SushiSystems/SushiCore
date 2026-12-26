# cuda_toolkit.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads the release of a CUDA toolkit on the disk and what its compiler builds for."""

from __future__ import annotations

import dataclasses
import logging
import re
import typing
from pathlib import Path

from ...proc import CommandRunner
from ...quiet_runner import quiet_runner
from .cuda_release import Version, parse_version
from .cuda_toolkit_installer import ToolkitInstallError, list_gpu_architectures, nvcc_in

_log = logging.getLogger(__name__)

#: The release in what ``nvcc --version`` prints, such as ``V12.6.20``.
K_NVCC_RELEASE = re.compile(r"\bV(\d+(?:\.\d+)+)")

#: What the SYCL compiler and the adapter build read below the root, beside nvcc.
K_PARTS = ("nvvm/libdevice", "include/cuda.h", "include/nvml.h")

#: Seconds ``nvcc --version`` may take.
K_VERSION_TIMEOUT = 60


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class CudaToolkit:
    """One CUDA toolkit, whoever installed it.

    Args:
        version: Its release, such as ``(12, 6, 20)``.
        architectures: What its compiler builds for, without the prefix, such as ``{"86", "89"}``.
    """

    version: Version
    architectures: frozenset[str]


def read_toolkit(root: Path, runner: CommandRunner | None = None,
                 exists: typing.Callable[[Path], bool] = Path.exists) -> CudaToolkit | None:
    """Ask the compiler of the toolkit at *root*; None when a part is missing or it fails.

    Args:
        runner: Runs the compiler; the quiet runner when ``None``.
        exists: Reports whether a path is on the disk.
    """
    missing = [part for part in K_PARTS if not exists(root / part)]
    if missing:
        _log.info("the CUDA toolkit at %s has no %s", root, ", ".join(missing))
        return None
    run, nvcc = runner or quiet_runner(), nvcc_in(root)
    code, out, err = run.capture([str(nvcc), "--version"], timeout=K_VERSION_TIMEOUT)
    release = K_NVCC_RELEASE.search(out or "")
    if code != 0 or release is None:
        _log.info("%s names no release (exit %d: %s)", nvcc, code, (err or "").strip())
        return None
    try:
        architectures = list_gpu_architectures(nvcc, runner=run)
    except ToolkitInstallError as error:
        _log.info("%s", error)
        return None
    return CudaToolkit(parse_version(release.group(1)), architectures)
