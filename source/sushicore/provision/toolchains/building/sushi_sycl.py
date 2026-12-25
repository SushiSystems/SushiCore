# sushi_sycl.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Describes building with SushiSYCL: its installed package beside the bundle's clang++."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import final

from ..sycl_toolchain import EnvironmentScript, SearchFolders
from ..toolchain_search import ToolchainSearch
from .llvm_bundle import bundle_compiler, bundle_root, sanitizer_folders
from .sanitizer_flags import clang_sanitizer_flags

#: The folder SushiSYCL is installed under, below a dependency root's toolchains.
K_FOLDER = "sushisycl"

#: The folder of an installed SushiSYCL that holds its CMake package.
K_PACKAGE_FOLDER = Path("lib") / "cmake" / "SushiSYCL"

#: The file that tells an install from another folder.
K_PACKAGE_FILE = K_PACKAGE_FOLDER / "SushiSYCLConfig.cmake"

#: The folders of an install that change what a program compiled with it holds.
K_IDENTITY_FOLDERS = ("bin", "include", "lib")

#: How many hex digits of the hash an identity keeps.
K_IDENTITY_LENGTH = 16


def package_root(search: ToolchainSearch) -> Path | None:
    """Return the prefix SushiSYCL is installed in, or None.

    A configured prefix is the only one read, so a wrong setting never falls back to another install.
    """
    pinned = search.configured(search.settings.sushisycl_root)
    if pinned is not None:
        return pinned if search.is_file(pinned / K_PACKAGE_FILE) else None
    return search.installed((K_FOLDER,), K_PACKAGE_FILE)


@final
class SushiSyclBuilding:
    """Answers for SushiSYCL, whose sushisycl++ runs in front of a clang++ for the host."""

    name = "sushisycl"
    description = "SushiSYCL (sushisycl++). Kernels for the CPU and for the GPUs CMake finds."
    compilers = ("clang", "clang++")
    missing_compiler = "The clang++ SushiSYCL compiles the host code with is not installed."
    install_note = ""
    uses_llvm_bundle = True

    def program(self, search: ToolchainSearch) -> str:
        """Return the package's sushisycl++, or ''."""
        root = package_root(search)
        if root is None:
            return ""
        driver = root / "bin" / ("sushisycl++.exe" if search.windows else "sushisycl++")
        return str(driver) if search.is_file(driver) else ""

    def compiler(self, search: ToolchainSearch) -> str:
        """Return the bundle's clang++, which compiles every source without a kernel."""
        return bundle_compiler(search) or self.compilers[1]

    def is_installed(self, search: ToolchainSearch) -> bool:
        """Tell whether the package's driver and a clang++ are both there."""
        return bool(self.program(search)) and bundle_root(search) is not None

    def install_advice(self, program: str) -> str:
        """Return the setting that names an installed package; *program* installs none."""
        return f"sushisycl_root in the cli/config.local.toml of {program}"

    def search_folders(self, search: ToolchainSearch) -> SearchFolders:
        """Return the package's folders, where its library loads its backends from."""
        root = package_root(search)
        if root is None:
            return SearchFolders()
        return SearchFolders(programs=(str(root / "bin"), *sanitizer_folders(search)),
                             libraries=(str(root / "lib"),))

    def environment_script(self, search: ToolchainSearch) -> EnvironmentScript | None:
        """Return none: its programs need folders on the paths and no script."""
        return None

    def sanitizer_flags(self, search: ToolchainSearch) -> str:
        """Return the flags of the bundle's clang++."""
        return clang_sanitizer_flags(search)

    def sanitizer_substitutes(self, search: ToolchainSearch) -> tuple[tuple[str, str], ...]:
        """Return none: its own compiler sanitizes."""
        return ()

    def definitions(self, search: ToolchainSearch) -> tuple[str, ...]:
        """Return the folder find_package(SushiSYCL) reads, once a package is found."""
        root = package_root(search)
        return () if root is None else (f"-DSushiSYCL_DIR={(root / K_PACKAGE_FOLDER).as_posix()}",)

    def settings(self, search: ToolchainSearch) -> dict[str, str]:
        """Return the package's root and the bundle's, whose clang++ compiles the host code."""
        found = {}
        root = package_root(search)
        if root is not None:
            found["sushisycl_root"] = str(root)
        bundle = bundle_root(search)
        if bundle is not None:
            found["llvm_root"] = str(bundle)
        return found

    def identity(self, search: ToolchainSearch) -> str:
        """Return the hash of the package's programs, headers and libraries, or ''."""
        root = package_root(search)
        if root is None:
            return ""
        digest = hashlib.sha256()
        for name in K_IDENTITY_FOLDERS:
            for path in sorted((root / name).rglob("*")):
                if path.is_file():
                    digest.update(path.relative_to(root).as_posix().encode("utf-8"))
                    digest.update(hashlib.sha256(path.read_bytes()).digest())
        return digest.hexdigest()[:K_IDENTITY_LENGTH]
