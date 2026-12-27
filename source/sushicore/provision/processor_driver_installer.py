# processor_driver_installer.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Downloads the packages of the processor's OpenCL driver from PyPI and unpacks them."""

from __future__ import annotations

import http.client
import shutil
import tempfile
import zipfile
from collections.abc import Callable
from pathlib import Path, PurePosixPath

from ..errors import SushiCoreError
from .download_checking import DownloadChecking
from .processor_driver import K_PROCESSOR_DRIVER, driver_in
from .processor_driver_layout import IProcessorDriverLayout, ProcessorDriver
from .toolchains.stamp import write_toolchain_stamp

#: The manifest entries the driver is made of: itself, oneTBB, what oneTBB needs, and the licences.
K_DRIVER_PACKAGES = (K_PROCESSOR_DRIVER, "tbb", "tcmlib", "intel-cmplr-lic-rt")

K_LICENCE_FOLDER = PurePosixPath("share/licenses")


class ProcessorDriverError(SushiCoreError, RuntimeError):
    """Reports a package of the driver that could not be downloaded or unpacked."""


def install_processor_driver(toolchains: Path, layout: IProcessorDriverLayout,
                             verifier: DownloadChecking,
                             fetch: Callable[[str, Path], None]) -> ProcessorDriver:
    """Install the driver under *toolchains* and return it; an earlier folder is replaced.

    Args:
        verifier: Names the pinned address of each package and checks its digest.
        fetch: Downloads an address into a file.

    Raises:
        ProcessorDriverError: A package could not be downloaded or unpacked, or holds no driver.
        DigestMismatchError: The SHA-256 of a package is not the one its entry pins.
        ConfigError: No fragment pins a package for this platform.
    """
    root = toolchains / K_PROCESSOR_DRIVER
    try:
        toolchains.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=toolchains.parent) as scratch:
            tree = Path(scratch) / "tree"
            for name in K_DRIVER_PACKAGES:
                archive = Path(scratch) / f"{name}.whl"
                fetch(verifier.pinned(name).url, archive)
                verifier.verify(name, archive)
                _unpack(archive, name, tree)
                archive.unlink()
            if driver_in(tree, layout) is None:
                raise ProcessorDriverError(
                    f"the packages hold no {layout.library} or no {layout.threading_library}")
            if root.exists():
                shutil.rmtree(root)
            shutil.move(str(tree), str(root))
        driver = driver_in(root, layout)
        if driver is None:
            raise ProcessorDriverError(f"{root} lost its libraries while it was written")
        layout.configure(driver)
    except (OSError, http.client.HTTPException, zipfile.BadZipFile) as error:
        raise ProcessorDriverError(f"{type(error).__name__}: {error}") from error
    write_toolchain_stamp(root, "PyPI", verifier.pinned(K_PROCESSOR_DRIVER).version)
    return driver


def _unpack(archive: Path, package: str, tree: Path) -> None:
    """Unpack the wheel *archive* of *package* into *tree*, as pip lays its files out."""
    with zipfile.ZipFile(archive) as wheel:
        for entry in wheel.infolist():
            if entry.is_dir():
                continue
            target = tree / _place(PurePosixPath(entry.filename), package)
            target.parent.mkdir(parents=True, exist_ok=True)
            with wheel.open(entry) as source, open(target, "wb") as copy:
                shutil.copyfileobj(source, copy)


def _place(entry: PurePosixPath, package: str) -> PurePosixPath:
    """Return where a file of a wheel goes: its data to the root, its licences under one folder.

    Raises:
        ProcessorDriverError: The name leaves the folder it is unpacked into.
    """
    if entry.is_absolute() or ".." in entry.parts or ":" in str(entry) or "\\" in str(entry):
        raise ProcessorDriverError(f"{package} holds a file named {entry}")
    top = entry.parts[0]
    if top.endswith(".dist-info"):
        return K_LICENCE_FOLDER / package / PurePosixPath(*entry.parts[1:])
    if top.endswith(".data") and len(entry.parts) > 2:
        return PurePosixPath(*entry.parts[2:])
    return entry
