# test_toolchain_search.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests where the files of a toolchain are looked for."""

from __future__ import annotations

from pathlib import Path

import pytest

from .invented_toolchain import memory_search

pytestmark = pytest.mark.small

K_ROOT = Path("/root")
K_LEGACY = Path("/legacy")
K_PROGRAM = Path("bin") / "clang++"


@pytest.mark.parametrize(("files", "expected"), [
    ({"/root/toolchains/new/bin/clang++", "/legacy/toolchains/new/bin/clang++"},
     K_ROOT / "toolchains" / "new"),
    ({"/legacy/toolchains/new/bin/clang++", "/root/toolchains/old/bin/clang++"},
     K_LEGACY / "toolchains" / "new"),
    ({"/root/toolchains/old/bin/clang++"}, K_ROOT / "toolchains" / "old"),
    (set(), None),
], ids=["the first root", "the preferred folder before the root", "another folder", "none"])
def test_the_folder_name_is_preferred_before_the_root(files, expected):
    """Check the order of the folder names and of the dependency roots."""
    search = memory_search(files, roots=(K_ROOT, K_LEGACY))
    assert search.installed(("new", "old"), K_PROGRAM) == expected


def test_the_first_program_on_path_is_taken():
    """Check that the names are asked in order and that none gives an empty text."""
    search = memory_search(on_path={"icpx": "/usr/bin/icpx", "icx": "/usr/bin/icx"})
    assert search.on_path("icx-cl", "icpx", "icx") == "/usr/bin/icpx"
    assert search.on_path("acpp") == ""


def test_an_empty_setting_is_no_path():
    """Check that an unset path does not become the working folder."""
    search = memory_search()
    assert search.configured("") is None
    assert search.configured("/opt/x") == Path("/opt/x")
