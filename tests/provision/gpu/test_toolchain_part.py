# test_toolchain_part.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what every part of a toolchain promises, on each implementation."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from sushicore.provision.gpu.rocm_device_libraries import RocmDeviceLibraries
from sushicore.provision.gpu.rocm_device_library_index import DeviceLibraryPackage
from sushicore.provision.gpu.toolchain_part import ToolchainPart
from sushicore.provision.gpu.toolchain_part_memory import InMemoryToolchainPart
from sushicore.provision.gpu.toolkit_vendor import ToolkitSourceError

from .debian_package import debian_package

pytestmark = pytest.mark.medium


class _Index:
    """Names the same package for every compiler."""

    def __init__(self, sha256: str) -> None:
        """Keeps the digest the package is said to have."""
        self._package = DeviceLibraryPackage("7.1.1", "https://example.invalid/libs.deb", sha256)

    def newest_readable_by(self, llvm_major: int) -> DeviceLibraryPackage:
        """Returns the package."""
        return self._package


class ToolchainPartContract:
    """The promises a caller of a toolchain part relies on."""

    def part(self) -> ToolchainPart:
        """Returns a part that can be installed."""
        raise NotImplementedError

    def failing_part(self) -> ToolchainPart:
        """Returns a part whose source answers something else."""
        raise NotImplementedError

    @pytest.fixture
    def toolchain(self, tmp_path) -> Path:
        """Makes a toolchain with a compiler's resource folder."""
        (tmp_path / "lib" / "clang" / "21").mkdir(parents=True)
        return tmp_path

    def test_it_is_recognised_once_it_was_installed(self, toolchain):
        """A second setup then leaves it alone."""
        part = self.part()
        before = part.is_installed(toolchain)

        part.install(toolchain)

        assert isinstance(part, ToolchainPart)
        assert part.name
        assert (before, part.is_installed(toolchain)) == (False, True)

    def test_a_failed_install_leaves_none_behind(self, toolchain):
        """The next setup then tries again."""
        part = self.failing_part()

        with pytest.raises(ToolkitSourceError):
            part.install(toolchain)

        assert not part.is_installed(toolchain)


class TestInMemoryToolchainPartKeepsTheContract(ToolchainPartContract):
    """The part that writes nothing."""

    def part(self) -> ToolchainPart:
        """Returns a part that remembers the tree."""
        return InMemoryToolchainPart()

    def failing_part(self) -> ToolchainPart:
        """Returns a part told to fail."""
        return InMemoryToolchainPart(fail_with=ToolkitSourceError("offline"))


class TestRocmDeviceLibrariesKeepTheContract(ToolchainPartContract):
    """The device libraries over a package that is never downloaded."""

    K_PACKAGE = debian_package({"opt/rocm/amdgcn/bitcode/ockl.bc": b"ockl",
                                "opt/rocm/share/doc/ROCm-Device-Libs/LICENSE.TXT": b"NCSA"})

    def part(self) -> ToolchainPart:
        """Returns the part over a package that is what the listing says."""
        return RocmDeviceLibraries(_Index(hashlib.sha256(self.K_PACKAGE).hexdigest()),
                                   lambda url: self.K_PACKAGE)

    def failing_part(self) -> ToolchainPart:
        """Returns the part over a package with another digest than the listing states."""
        return RocmDeviceLibraries(_Index("0" * 64), lambda url: self.K_PACKAGE)
