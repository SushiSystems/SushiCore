# llvm_bundle.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the clang++ of the intel/llvm bundle, which two toolchains compile host code with."""

from __future__ import annotations

from pathlib import Path

from ...dependency_home import DependencyHome
from ..stamp import toolchains_dir
from ..toolchain_search import ToolchainSearch

#: The folder names a bundle is installed under, the preferred one first.
K_BUNDLE_FOLDERS = ("llvm-sycl", "llvm-sycl-nightly")


def bundle_folder(home: DependencyHome | None) -> Path:
    """Return the folder setup installs the bundle in, below *home* or the default home."""
    return toolchains_dir(home=home) / K_BUNDLE_FOLDERS[0]


def clang_name(search: ToolchainSearch) -> str:
    """Return the file name of clang++ on the platform of *search*."""
    return "clang++.exe" if search.windows else "clang++"


def bundle_root(search: ToolchainSearch) -> Path | None:
    """Return the bundle that holds a clang++: the configured one, else the first installed one."""
    relative = Path("bin") / clang_name(search)
    pinned = search.configured(search.settings.llvm_root)
    if pinned is not None and search.is_file(pinned / relative):
        return pinned
    return search.installed(K_BUNDLE_FOLDERS, relative)


def bundle_compiler(search: ToolchainSearch) -> str:
    """Return the path of the bundle's clang++, or '' when no bundle holds one."""
    root = bundle_root(search)
    return "" if root is None else str(root / "bin" / clang_name(search))


def bundle_compiler_pair(search: ToolchainSearch) -> tuple[str, str] | None:
    """Return the bundle's clang and clang++, or None when no bundle holds them."""
    found = bundle_compiler(search)
    if not found:
        return None
    compiler = Path(found)
    return str(compiler.with_name(compiler.name.replace("++", ""))), found


def sanitizer_folders(search: ToolchainSearch) -> tuple[str, ...]:
    """Return the folders of the bundle's sanitizer DLLs, which exist on Windows only."""
    root = bundle_root(search)
    if not search.windows or root is None:
        return ()
    return tuple(str(folder) for folder in
                 sorted((root / "lib" / "clang").glob("*/lib/windows")))
