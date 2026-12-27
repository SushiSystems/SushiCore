# test_processor_driver.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests finding the driver setup unpacked."""

from __future__ import annotations

import pytest

from sushicore.provision.dependency_home import DependencyHome
from sushicore.provision.processor_driver import K_DRIVER_STAMP, find_processor_driver

from .processor_fakes import unpacked

pytestmark = pytest.mark.medium


@pytest.mark.parametrize(("platform", "library", "threads"), [
    ("windows", "Library/bin/intelocl64.dll", "Library/bin/tbb12.dll"),
    ("linux", "lib/libintelocl.so", "lib/libtbb.so.12"),
])
def test_the_driver_is_found_wherever_the_wheel_put_it(tmp_path, platform, library, threads):
    """Looks for the two file names of the platform below the folder."""
    root = unpacked(tmp_path, library, threads)
    driver = find_processor_driver(platform, DependencyHome(lambda: tmp_path))
    assert (driver.root, driver.library, driver.threading_library) == (
        root, root / library, root / threads)


@pytest.mark.parametrize(("platform", "files"), [
    ("windows", ("intelocl64.dll",)), ("darwin", ("intelocl64.dll", "tbb12.dll")),
], ids=["no oneTBB", "a platform without the driver"])
def test_a_folder_that_is_no_whole_driver_is_not_one(tmp_path, platform, files):
    """Lets the next setup fetch the driver again."""
    unpacked(tmp_path, *files)
    assert find_processor_driver(platform, DependencyHome(lambda: tmp_path)) is None


def test_an_install_that_did_not_finish_is_no_driver(tmp_path):
    """Takes the stamp, which setup writes last, for the sign of a whole one."""
    root = unpacked(tmp_path, "intelocl64.dll", "tbb12.dll")
    (root / K_DRIVER_STAMP).unlink()
    assert find_processor_driver("windows", DependencyHome(lambda: tmp_path)) is None
