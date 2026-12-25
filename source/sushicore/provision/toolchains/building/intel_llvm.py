# intel_llvm.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Describes building with the intel/llvm bundle, whose clang++ compiles SYCL with -fsycl."""

from __future__ import annotations

from typing import final

from ..sycl_toolchain import EnvironmentScript, SearchFolders, setup_command
from ..toolchain_search import ToolchainSearch
from .llvm_bundle import bundle_compiler, bundle_root, sanitizer_folders
from .sanitizer_flags import clang_sanitizer_flags


@final
class IntelLlvmBuilding:
    """Answers for the intel/llvm bundle."""

    name = "intel-llvm"
    description = "Primary, vendor-neutral. intel/llvm nightly (clang++ -fsycl)."
    compilers = ("clang", "clang++")
    missing_compiler = "The intel/llvm bundle (clang++) is not installed."
    install_note = ""
    uses_llvm_bundle = True

    def program(self, search: ToolchainSearch) -> str:
        """Return the bundle's clang++, or ''."""
        return bundle_compiler(search)

    def compiler(self, search: ToolchainSearch) -> str:
        """Return the bundle's clang++, or the one PATH names."""
        return bundle_compiler(search) or self.compilers[1]

    def is_installed(self, search: ToolchainSearch) -> bool:
        """Tell whether a bundle holds clang++."""
        return bundle_root(search) is not None

    def install_advice(self, program: str) -> str:
        """Return the setup command of *program*."""
        return setup_command(program, self.name)

    def search_folders(self, search: ToolchainSearch) -> SearchFolders:
        """Return the bundle's own folders and those of its sanitizer DLLs."""
        root = bundle_root(search)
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
        """Return none: CMake finds the headers beside the compiler."""
        return ()

    def settings(self, search: ToolchainSearch) -> dict[str, str]:
        """Return the bundle's root."""
        root = bundle_root(search)
        return {} if root is None else {"llvm_root": str(root)}

    def identity(self, search: ToolchainSearch) -> str:
        """Return none: the clang++ of a bundle names the bundle."""
        return ""
