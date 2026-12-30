# sushisycl_fakes.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Archives, pins and a compiler that stand in for what SushiSYCL's installer downloads."""

from __future__ import annotations

import hashlib
import io
import zipfile
from collections.abc import Mapping
from pathlib import Path

from sushicore.deps_fragment import Download
from sushicore.devices import DeviceSelection
from sushicore.provision.config import ProvisionSettings
from sushicore.provision.dependency_home import DependencyHome
from sushicore.provision.download_verifier import DownloadVerifier
from sushicore.provision.nvidia_licence import K_CUDA_LICENCE
from sushicore.provision.install_context import InstallContext
from sushicore.provision.licence_consent_memory import granted_consent
from sushicore.provision.toolchain_selection import ToolchainSelection
from sushicore.provision.toolchains.toolchain import ToolchainEnv

#: The settings file as a release of SushiSYCL holds it.
K_SETTINGS = ("# Read by sushisycl++ in the folder it lies in.\nformat_version = 1\nfront_end = ''\n"
              "nvidia_tools = ''\namd_tools = ''\nplugins = '../lib'\n")

#: The files that make a folder an installed SushiSYCL.
K_PACKAGE = {"lib/cmake/SushiSYCL/SushiSYCLConfig.cmake": b"",
             "bin/sushisycl.toml": K_SETTINGS.encode()}

K_NVCC = {"cuda_nvcc-12/bin/ptxas": b"ptxas",
          "cuda_nvcc-12/nvvm/libdevice/libdevice.10.bc": b"libdevice"}
K_CUDART = {"cuda_cudart-12/include/cuda.h": b"cuda.h"}


def zipped(files: Mapping[str, bytes]) -> bytes:
    """Return a zip of *files*."""
    held = io.BytesIO()
    with zipfile.ZipFile(held, "w") as bundle:
        for name, content in files.items():
            bundle.writestr(name, content)
    return held.getvalue()


class Releases:
    """A server of archives and the manifest that pins them."""

    def __init__(self) -> None:
        """Hold no archive."""
        self._archives: dict[str, bytes] = {}
        self._pins: dict[str, Download] = {}
        self.fetched: list[str] = []

    def publish(self, entry: str, version: str, files: Mapping[str, bytes]) -> Releases:
        """Pin *version* of *entry*, an archive of *files*, and serve it."""
        content = zipped(files)
        url = f"https://example.invalid/{entry}-{version}.zip"
        self._archives[url] = content
        self._pins[entry] = Download(entry, version, url, hashlib.sha256(content).hexdigest())
        return self

    def spoil(self, entry: str) -> None:
        """Serve other bytes than the pinned ones for *entry*."""
        self._archives[self._pins[entry].url] = b"other bytes"

    def lose(self, entry: str) -> None:
        """Answer the download of *entry* with a failure."""
        del self._archives[self._pins[entry].url]

    def fetch(self, url: str, dest: Path) -> None:
        """Write the archive at *url* to *dest*."""
        self.fetched.append(url)
        if url not in self._archives:
            raise OSError("no route to host")
        dest.write_bytes(self._archives[url])

    def verifier(self) -> DownloadVerifier:
        """Return the verifier of the pins."""
        return DownloadVerifier({name: pin.sha256 for name, pin in self._pins.items()}, self._pins)


def install_context(home: Path, releases: Releases | None = None, *,
                    devices: DeviceSelection = DeviceSelection(()), dry_run: bool = False,
                    accepted: bool = True, refresh: bool = False, **settings: str) -> InstallContext:
    """Return a Linux run over the dependency root *home* that installs SushiSYCL.

    Args:
        accepted: Whether the user accepted NVIDIA's licence.
        settings: The module's settings, such as ``llvm_root``.
    """
    return InstallContext(
        cfg=ProvisionSettings(platform="linux", **settings), home=DependencyHome(lambda: home),
        selection=ToolchainSelection(frozenset({"sushisycl"}), gpu=True), dry_run=dry_run,
        refresh_toolchains=refresh, devices=devices,
        consent=granted_consent(*([K_CUDA_LICENCE] if accepted else [])),
        verifier=(releases or Releases()).verifier())


def toolchain_env(console) -> ToolchainEnv:
    """Return what a run hands an installer, with no package manager."""
    return ToolchainEnv(console=console, managers=[], mgr=None, vcpkg=None,
                        install_oneapi=lambda _ctx: True)


def plant_package(root: Path, settings: str = K_SETTINGS) -> Path:
    """Write an installed SushiSYCL at *root* and return it."""
    for name, content in K_PACKAGE.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    (root / "bin/sushisycl.toml").write_text(settings, encoding="utf-8", newline="\n")
    return root


def plant_clang(root: Path) -> Path:
    """Write a file in the place of the clang++ of the bundle at *root* and return the root."""
    (root / "bin").mkdir(parents=True, exist_ok=True)
    (root / "bin" / "clang++").touch()
    return root
