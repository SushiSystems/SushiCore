# test_adaptive_cpp.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that AdaptiveCpp's answers come from the pinned acpp, then the installed one, then PATH."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.toolchains.building.adaptive_cpp import AdaptiveCppBuilding

from ..invented_toolchain import memory_search

pytestmark = pytest.mark.small

K_ROOTS = (Path("/deps"),)
K_PINNED = "/pinned/bin/acpp"


def _installed() -> str:
    """Return the path a default install of AdaptiveCpp has below the dependency root."""
    probed: list[str] = []
    search = memory_search(roots=K_ROOTS)
    search = type(search)(search.settings, K_ROOTS,
                          is_file=lambda path: bool(probed.append(path.as_posix())),
                          which=lambda _name: None, first_glob=lambda _patterns: "")
    AdaptiveCppBuilding().program(search)
    return next(path for path in probed if path.endswith("/bin/acpp"))


@pytest.mark.parametrize(("pinned", "installed", "expected"), [
    (True, True, K_PINNED),
    (False, True, "installed"),
    (False, False, "/usr/bin/acpp"),
], ids=["the pinned one", "the installed one", "PATH"])
def test_the_compiler_is_the_first_one_found(pinned, installed, expected):
    """Check the order of the setting, the dependency roots and PATH."""
    place = _installed()
    files = {K_PINNED} if pinned else set()
    files |= {place} if installed else set()
    search = memory_search(files, roots=K_ROOTS, on_path={"acpp": "/usr/bin/acpp"},
                           acpp_exe=K_PINNED)
    found = Path(AdaptiveCppBuilding().compiler(search))
    assert found == Path(place if expected == "installed" else expected)


def test_an_acpp_on_path_adds_no_folder_and_no_setting():
    """Check that a compiler the user put on PATH is left where it is."""
    search = memory_search(on_path={"acpp": "/usr/bin/acpp"})
    building = AdaptiveCppBuilding()
    assert building.search_folders(search).programs == ()
    assert building.settings(search) == {}


def test_a_pinned_acpp_brings_the_libraries_beside_it():
    """Check that a run finds the run-time libraries of the acpp that compiled it."""
    search = memory_search({K_PINNED}, acpp_exe=K_PINNED)
    folders = AdaptiveCppBuilding().search_folders(search)
    assert folders.programs == (str(Path("/pinned/bin")),)
    assert folders.libraries == (str(Path("/pinned/lib")),)
