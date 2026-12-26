# rocm_device_libraries.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Installs the ROCm device libraries a SYCL compiler reads into that compiler's own folder.

``clang`` looks for them in its resource folder before it looks in any toolkit, so no build names
a path. The reasoning is in docs/design/GPU_TOOLKIT_SELECTION/README.md.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import typing
from pathlib import Path, PurePosixPath

from ..toolchains.toolchain_licence import licence_path
from .deb_archive import DebArchiveError, read_deb_files
from .rocm_device_library_index import (
    DeviceLibraryPackage, RocmDeviceLibraryIndex, fetch_bytes)
from .toolkit_vendor import ToolkitSourceError

#: Where ``clang`` looks for the libraries, below its resource folder.
K_BITCODE_FOLDER = Path("lib") / "amdgcn" / "bitcode"

#: A library every AMD kernel is linked with, used to recognise an install.
K_COMMON_LIBRARY = "ockl.bc"

#: The component the licence text is installed under in the toolchain.
K_COMPONENT = "rocm-device-libs"

K_LICENCE_NAME = "LICENSE.TXT"


class DeviceLibraryError(ToolkitSourceError):
    """The device libraries could not be found, verified or unpacked."""


class IDeviceLibraryIndex(typing.Protocol):
    """Names the package of device libraries a compiler reads."""

    def newest_readable_by(self, llvm_major: int) -> DeviceLibraryPackage | None:
        """Return the newest package an LLVM of *llvm_major* reads, or None."""
        ...


@typing.final
class RocmDeviceLibraries:
    """The :class:`ToolchainPart` that lets a compiler build kernels for AMD cards.

    Args:
        index: Names the package to install.
        fetch: Returns the body at a URL; raises ``OSError`` when it cannot.
    """

    def __init__(self, index: IDeviceLibraryIndex | None = None,
                 fetch: typing.Callable[[str], bytes] = fetch_bytes) -> None:
        """Store the index and the fetcher."""
        self._index = index or RocmDeviceLibraryIndex()
        self._fetch = fetch

    @property
    def name(self) -> str:
        """Return ``ROCm device libraries``."""
        return "ROCm device libraries"

    def is_installed(self, toolchain_root: Path) -> bool:
        """Report whether the compiler's resource folder holds the libraries."""
        resource = _resource_folder(toolchain_root)
        return (resource is not None
                and (resource / K_BITCODE_FOLDER / K_COMMON_LIBRARY).is_file())

    def install(self, toolchain_root: Path) -> None:
        """Install the newest libraries the compiler at *toolchain_root* reads, and their licence.

        Raises:
            DeviceLibraryError: No package fits, or the one that does could not be downloaded,
                verified or unpacked.
        """
        resource = _resource_folder(toolchain_root)
        if resource is None:
            raise DeviceLibraryError(f"{toolchain_root} holds no clang resource folder")
        package = self._index.newest_readable_by(int(resource.name))
        if package is None:
            raise DeviceLibraryError(f"AMD publishes none that LLVM {resource.name} reads")
        libraries, licence = _contents(self._download(package), package)
        text = licence_path(toolchain_root, K_COMPONENT)
        text.parent.mkdir(parents=True, exist_ok=True)
        text.write_bytes(licence)
        _replace_folder(resource / K_BITCODE_FOLDER, libraries)

    def _download(self, package: DeviceLibraryPackage) -> bytes:
        """Return the package's bytes once their digest matches the stated one."""
        try:
            content = self._fetch(package.url)
        except OSError as error:
            raise DeviceLibraryError(f"{package.url} could not be downloaded: {error}") from error
        digest = hashlib.sha256(content).hexdigest()
        if digest != package.sha256:
            raise DeviceLibraryError(
                f"{package.url} has the SHA-256 {digest}, and AMD states {package.sha256}")
        return content


def _resource_folder(toolchain_root: Path) -> Path | None:
    """Return ``lib/clang/<LLVM release>`` of the toolchain, or None when it has none."""
    folders = [path for path in (toolchain_root / "lib" / "clang").glob("*") if path.name.isdigit()]
    return max(folders, key=lambda path: int(path.name), default=None)


def _contents(content: bytes, package: DeviceLibraryPackage) -> tuple[dict[str, bytes], bytes]:
    """Return the bitcode of the package by file name, and its licence text."""
    try:
        files = {PurePosixPath(name): data for name, data in read_deb_files(content).items()}
    except DebArchiveError as error:
        raise DeviceLibraryError(f"{package.url} could not be unpacked: {error}") from error
    libraries = {path.name: data for path, data in files.items()
                 if path.suffix == ".bc" and path.parent.name == K_BITCODE_FOLDER.name}
    licences = [data for path, data in files.items() if path.name == K_LICENCE_NAME]
    if K_COMMON_LIBRARY not in libraries or not licences:
        raise DeviceLibraryError(f"{package.url} lacks {K_COMMON_LIBRARY} or its licence text")
    return libraries, licences[0]


def _replace_folder(folder: Path, files: dict[str, bytes]) -> None:
    """Write *files* beside *folder* and move them into its place once all are written."""
    staging = folder.with_name(f".{folder.name}")
    try:
        shutil.rmtree(staging, ignore_errors=True)
        staging.mkdir(parents=True)
        for name, data in files.items():
            (staging / name).write_bytes(data)
        if folder.exists():
            shutil.rmtree(folder)
        os.replace(staging, folder)
    except OSError as error:
        shutil.rmtree(staging, ignore_errors=True)
        raise DeviceLibraryError(f"{folder} could not be written: {error}") from error
