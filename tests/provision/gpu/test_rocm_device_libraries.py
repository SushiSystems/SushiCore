# test_rocm_device_libraries.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests installing the ROCm device libraries into a compiler."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from sushicore.provision.gpu.rocm_device_libraries import DeviceLibraryError, RocmDeviceLibraries
from sushicore.provision.gpu.rocm_device_library_index import DeviceLibraryPackage
from sushicore.provision.toolchains.toolchain_licence import licence_path

from .debian_package import debian_package

pytestmark = pytest.mark.medium

K_FOLDER = "opt/rocm-7.1.1"
K_FILES = {f"{K_FOLDER}/amdgcn/bitcode/ockl.bc": b"ockl",
           f"{K_FOLDER}/amdgcn/bitcode/ocml.bc": b"ocml",
           f"{K_FOLDER}/lib/cmake/AMDDeviceLibsConfig.cmake": b"cmake",
           f"{K_FOLDER}/share/doc/ROCm-Device-Libs/LICENSE.TXT": b"NCSA"}
K_URL = "https://example.invalid/libs.deb"


class _Index:
    """Answers one package and remembers which compiler asked."""

    def __init__(self, package: DeviceLibraryPackage | None) -> None:
        """Keeps the answer."""
        self._package = package
        self.asked: list[int] = []

    def newest_readable_by(self, llvm_major: int) -> DeviceLibraryPackage | None:
        """Returns the package."""
        self.asked.append(llvm_major)
        return self._package


@pytest.fixture
def toolchain(tmp_path) -> Path:
    """Makes a compiler of LLVM 21 whose folder also holds a leftover of LLVM 9."""
    for major in ("9", "21"):
        (tmp_path / "lib/clang" / major / "include").mkdir(parents=True)
    return tmp_path


def _part(files: dict[str, bytes] = K_FILES, sha256: str | None = None) -> RocmDeviceLibraries:
    """Returns the part over a package of *files*, whose stated digest *sha256* replaces."""
    content = debian_package(files)
    digest = sha256 or hashlib.sha256(content).hexdigest()
    return RocmDeviceLibraries(_Index(DeviceLibraryPackage("7.1.1", K_URL, digest)),
                               lambda url: {K_URL: content}[url])


def test_the_bitcode_and_its_licence_land_where_clang_and_a_reader_look(toolchain):
    """Leaves out the files a compiler does not read."""
    part = _part()
    assert not part.is_installed(toolchain)

    part.install(toolchain)

    folder = toolchain / "lib/clang/21/lib/amdgcn/bitcode"
    assert part.is_installed(toolchain)
    assert {path.name: path.read_bytes() for path in folder.iterdir()} == {
        "ockl.bc": b"ockl", "ocml.bc": b"ocml"}
    assert licence_path(toolchain, "rocm-device-libs").read_bytes() == b"NCSA"


def test_an_older_install_is_replaced_whole(toolchain):
    """Leaves no library of the release before."""
    folder = toolchain / "lib/clang/21/lib/amdgcn/bitcode"
    folder.mkdir(parents=True)
    (folder / "opencl.bc").write_bytes(b"old")

    _part().install(toolchain)

    assert sorted(path.name for path in folder.parent.iterdir()) == ["bitcode"]
    assert sorted(path.name for path in folder.iterdir()) == ["ockl.bc", "ocml.bc"]


@pytest.mark.parametrize(("part", "message"), [
    (_part(sha256="0" * 64), "AMD states 0000"),
    (_part({name: data for name, data in K_FILES.items() if "LICENSE" not in name}), "licence"),
    (_part({name: data for name, data in K_FILES.items() if "ockl" not in name}), "ockl.bc"),
    (RocmDeviceLibraries(_Index(None)), "none that LLVM 21 reads"),
], ids=["another digest", "no licence", "no library", "no release"])
def test_a_package_that_does_not_hold_what_it_should_installs_nothing(toolchain, part, message):
    """Says why, and leaves the compiler as it was."""
    with pytest.raises(DeviceLibraryError, match=message):
        part.install(toolchain)

    assert not (toolchain / "lib/clang/21/lib").exists()
    assert not licence_path(toolchain, "rocm-device-libs").exists()


def test_a_folder_without_a_compiler_is_refused(tmp_path):
    """Asks for no package then."""
    index = _Index(None)

    with pytest.raises(DeviceLibraryError, match="no clang resource folder"):
        RocmDeviceLibraries(index).install(tmp_path)

    assert index.asked == []
