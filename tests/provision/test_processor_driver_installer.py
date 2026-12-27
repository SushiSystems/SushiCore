# test_processor_driver_installer.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests downloading and unpacking the driver from wheels made here."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.errors import ConfigError, DigestMismatchError
from sushicore.provision.dependency_home import DependencyHome
from sushicore.provision.download_verifier import DownloadVerifier
from sushicore.provision.processor_driver import K_LAYOUTS, find_processor_driver
from sushicore.provision.processor_driver_installer import (
    ProcessorDriverError, install_processor_driver)

from .processor_fakes import K_WINDOWS_WHEELS, WheelIndex, unpacked

pytestmark = pytest.mark.medium


def _install(home: Path, index: WheelIndex, *, digests=None, downloads=None, fetch=None):
    """Install the driver of Windows from *index* below *home*."""
    pins = index.downloads() if downloads is None else downloads
    verifier = DownloadVerifier(
        digests or {name: pin.sha256 for name, pin in pins.items()}, pins)
    return install_processor_driver(home / "toolchains", K_LAYOUTS["windows"], verifier,
                                    fetch or index.fetch)


def test_the_four_packages_become_one_driver(tmp_path):
    """Lays the data of every wheel out under one root, with the licence texts beside it."""
    index = WheelIndex()

    driver = _install(tmp_path, index)

    folder = tmp_path / "toolchains" / "intel-opencl-rt"
    assert index.fetched == ["intel-opencl-rt", "tbb", "tcmlib", "intel-cmplr-lic-rt"]
    assert driver.library == folder / "Library" / "bin" / "intelocl64.dll"
    assert (folder / "Library" / "bin" / "tcm.dll").read_bytes() == b"composer"
    assert (folder / "share" / "licenses" / "intel-opencl-rt" / "LICENSE.txt").is_file()
    assert (folder / "Library" / "bin" / "cl.cfg").read_text(encoding="utf-8").splitlines() == [
        "CL_CONFIG_USE_VTUNE = False", f"CL_CONFIG_TBB_DLL_PATH = {folder / 'Library' / 'bin'}"]
    assert find_processor_driver("windows", DependencyHome(lambda: tmp_path)) == driver
    assert [path.name for path in tmp_path.iterdir()] == ["toolchains"]


def test_an_unfinished_folder_is_replaced(tmp_path):
    """Keeps no file of the earlier attempt."""
    root = unpacked(tmp_path, "left_over.dll")
    _install(tmp_path, WheelIndex())
    assert not (root / "left_over.dll").exists()


@pytest.mark.parametrize("name", ["../outside.dll", "/outside.dll", "C:/outside.dll"])
def test_a_wheel_that_names_a_file_outside_its_folder_is_refused(tmp_path, name):
    """Writes nothing of the driver then."""
    index = WheelIndex({**K_WINDOWS_WHEELS, "tbb": {name: b"x"}})
    with pytest.raises(ProcessorDriverError, match="tbb holds a file named"):
        _install(tmp_path, index)
    assert list((tmp_path / "toolchains").iterdir()) == []


def test_packages_without_the_driver_are_refused(tmp_path):
    """Names the file that a new release may have renamed."""
    index = WheelIndex({**K_WINDOWS_WHEELS, "tbb": {"readme.txt": b"x"}})
    with pytest.raises(ProcessorDriverError, match="tbb12.dll"):
        _install(tmp_path, index)


def test_a_wheel_with_another_digest_stops_the_install(tmp_path):
    """Leaves no driver behind."""
    index = WheelIndex()
    with pytest.raises(DigestMismatchError):
        _install(tmp_path, index, digests={"intel-opencl-rt": "0" * 64})
    assert index.fetched == ["intel-opencl-rt"]
    assert list((tmp_path / "toolchains").iterdir()) == []


def test_a_package_no_fragment_pins_stops_the_install(tmp_path):
    """Downloads no file whose digest nobody stated."""
    index = WheelIndex()
    pins = index.downloads()
    del pins["tcmlib"]
    with pytest.raises(ConfigError, match="tcmlib"):
        _install(tmp_path, index, downloads=pins)


def test_a_download_that_fails_says_why(tmp_path):
    """Turns the error of the network into the error of the driver."""
    def offline(url, target):
        """Fail as an unreachable host does."""
        raise OSError("no route to host")

    with pytest.raises(ProcessorDriverError, match="no route to host"):
        _install(tmp_path, WheelIndex(), fetch=offline)
