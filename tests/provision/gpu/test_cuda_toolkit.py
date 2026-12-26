# test_cuda_toolkit.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The compiler of a CUDA toolkit says its release and what it builds for."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.gpu.cuda_toolkit import K_PARTS, CudaToolkit, read_toolkit

pytestmark = pytest.mark.small

K_ROOT = Path("cuda")

#: What nvcc 12.6 prints for ``--version``.
K_VERSION_TEXT = """nvcc: NVIDIA (R) Cuda compiler driver
Copyright (c) 2005-2024 NVIDIA Corporation
Built on Thu_Jun__6_03:03:05_Pacific_Daylight_Time_2024
Cuda compilation tools, release 12.6, V12.6.20
Build cuda_12.6.r12.6/compiler.34431801_0
"""


class _Nvcc:
    """Answers the two questions a toolkit is asked."""

    def __init__(self, version: tuple[int, str] = (0, K_VERSION_TEXT),
                 architectures: tuple[int, str] = (0, "compute_86\ncompute_89\n")) -> None:
        """Keep the exit code and the text of each answer."""
        self._answers = {"--version": version, "--list-gpu-arch": architectures}

    def capture(self, argv: list[str], **options: object) -> tuple[int, str, str]:
        """Return the answer to the option in *argv*."""
        code, text = self._answers[argv[1]]
        return code, text, ""


def test_the_release_and_the_architectures_are_read():
    """Check both against the text of a real nvcc 12.6."""
    assert read_toolkit(K_ROOT, _Nvcc(), lambda path: True) == CudaToolkit(
        (12, 6, 20), frozenset({"86", "89"}))


@pytest.mark.parametrize("nvcc", [
    _Nvcc(version=(1, K_VERSION_TEXT)),
    _Nvcc(version=(0, "no release here")),
    _Nvcc(architectures=(1, "")),
], ids=["does-not-run", "names-no-release", "names-no-architecture"])
def test_a_compiler_that_does_not_answer_is_no_toolkit(nvcc):
    """Check that a broken install is reported as none instead of raising."""
    assert read_toolkit(K_ROOT, nvcc, lambda path: True) is None


@pytest.mark.parametrize("part", K_PARTS)
def test_a_toolkit_without_one_of_its_parts_is_none(part):
    """Check a compiler that runs while its device libraries or headers are elsewhere."""
    assert read_toolkit(K_ROOT, _Nvcc(), lambda path: path != K_ROOT / part) is None
