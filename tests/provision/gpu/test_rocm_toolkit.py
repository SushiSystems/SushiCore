# test_rocm_toolkit.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""A ROCm toolkit builds for the cards it has a device library of."""

from __future__ import annotations

import pytest

from sushicore.provision.gpu.rocm_toolkit import built_targets

pytestmark = pytest.mark.medium


@pytest.mark.parametrize("folder", [
    "amdgcn/bitcode", "lib/llvm/amdgcn/bitcode", "lib/llvm/lib/clang/19/lib/amdgcn/bitcode",
])
def test_each_isa_library_is_a_target(tmp_path, folder):
    """Check every place a release of ROCm keeps them, and that the other libraries are none."""
    libraries = tmp_path / folder
    libraries.mkdir(parents=True)
    for name in ("oclc_isa_version_1036.bc", "oclc_isa_version_90a.bc", "ocml.bc"):
        (libraries / name).touch()

    assert built_targets(tmp_path) == {"gfx1036", "gfx90a"}


def test_a_folder_without_libraries_builds_for_nothing(tmp_path):
    """Check a root that holds the runtime alone."""
    assert built_targets(tmp_path) == frozenset()
