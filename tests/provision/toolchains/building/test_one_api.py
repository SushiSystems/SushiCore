# test_one_api.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests where oneAPI's compiler and its root are found."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.toolchains.building.one_api import OneApiBuilding

from ..invented_toolchain import memory_search

pytestmark = pytest.mark.small

K_ROOT = "C:/Intel/oneAPI"
K_COMPILER = f"{K_ROOT}/compiler/2026.0/bin/icx-cl.exe"


@pytest.mark.parametrize(("files", "glob", "on_path", "expected"), [
    ({"C:/pinned/icx-cl.exe"}, K_COMPILER, {}, "C:/pinned/icx-cl.exe"),
    (set(), K_COMPILER, {"icx-cl": "C:/path/icx-cl.exe"}, K_COMPILER),
    (set(), "", {"icx": "C:/path/icx.exe"}, "C:/path/icx.exe"),
    (set(), "", {}, ""),
], ids=["the pinned one", "the install folder", "PATH", "none"])
def test_the_compiler_is_the_first_one_found(files, glob, on_path, expected):
    """Check the order of the setting, the install folders and PATH."""
    search = memory_search(files, glob=glob, on_path=on_path, platform="windows",
                           icx_compiler="C:/pinned/icx-cl.exe")
    found = OneApiBuilding().program(search)
    assert (Path(found) if found else found) == (Path(expected) if expected else "")


def test_the_root_of_a_found_compiler_is_recorded_beside_it():
    """Check that setup writes both settings when the installer left the compiler off PATH."""
    search = memory_search({f"{K_ROOT}/setvars.bat"}, glob=K_COMPILER, platform="windows")
    found = OneApiBuilding().settings(search)
    assert found == {"icx_compiler": K_COMPILER, "oneapi_root": str(Path(K_ROOT))}


def test_a_root_without_its_script_is_not_recorded():
    """Check that a folder that is not a oneAPI install leaves the setting alone."""
    search = memory_search(glob=K_COMPILER, platform="windows", oneapi_root="C:/elsewhere")
    assert OneApiBuilding().settings(search) == {"icx_compiler": K_COMPILER}
