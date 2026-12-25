# one_api.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Describes building with Intel oneAPI, whose compiler is icpx, or icx-cl on Windows."""

from __future__ import annotations

from pathlib import Path
from typing import final

from ..sycl_toolchain import EnvironmentScript, SearchFolders, setup_command
from ..toolchain_search import ToolchainSearch
from .llvm_bundle import bundle_compiler_pair
from .sanitizer_flags import K_ASAN_FLAGS, K_ASAN_FLAGS_WINDOWS, host_pass_only

#: Where the installer puts the compiler, which it leaves off PATH.
K_ICX_GLOBS = (
    "C:/Program Files (x86)/Intel/oneAPI/compiler/*/bin/icx-cl.exe",
    "C:/Program Files/Intel/oneAPI/compiler/*/bin/icx-cl.exe",
)
K_ICX_GLOBS_LINUX = (
    "/opt/intel/oneapi/compiler/*/bin/icpx",
    "/opt/intel/oneapi/compiler/*/bin/icx",
)

#: The folder an installed compiler lies in, ``<root>/compiler/<version>/bin``, seen from the root.
K_COMPILER_DEPTH = 4

#: The compiler of a Windows build, which takes the options of MSVC's.
K_WINDOWS_COMPILER = "icx-cl"


@final
class OneApiBuilding:
    """Answers for Intel oneAPI."""

    name = "oneapi"
    description = "Intel oneAPI (icpx / icx-cl), several GB. For VTune/Advisor profiling."
    compilers = ("icx", "icpx")
    missing_compiler = "Intel oneAPI (icx-cl) is not installed."
    install_note = "oneAPI is a download of several GB."
    uses_llvm_bundle = False

    def program(self, search: ToolchainSearch) -> str:
        """Return the configured compiler, else the one of an install folder, else PATH's."""
        pinned = search.configured(search.settings.icx_compiler)
        if pinned is not None and search.is_file(pinned):
            return str(pinned)
        return (search.matching(K_ICX_GLOBS if search.windows else K_ICX_GLOBS_LINUX)
                or search.on_path(K_WINDOWS_COMPILER, "icpx", "icx"))

    def compiler(self, search: ToolchainSearch) -> str:
        """Return the found compiler, or the name setvars puts on PATH."""
        return self.program(search) or (
            K_WINDOWS_COMPILER if search.windows else self.compilers[1])

    def is_installed(self, search: ToolchainSearch) -> bool:
        """Tell whether an Intel compiler is configured, installed or on PATH."""
        return bool(self.program(search))

    def install_advice(self, program: str) -> str:
        """Return the setup command of *program*."""
        return setup_command(program, self.name)

    def search_folders(self, search: ToolchainSearch) -> SearchFolders:
        """Return none: setvars puts its folders on the paths."""
        return SearchFolders()

    def environment_script(self, search: ToolchainSearch) -> EnvironmentScript | None:
        """Return setvars.sh of the configured oneAPI, else of the one holding the compiler."""
        root = self._root(search, self.program(search))
        return None if root is None else EnvironmentScript(root / "setvars.sh", ("--force",))

    def sanitizer_flags(self, search: ToolchainSearch) -> str:
        """Return flags for the host pass alone: icpx warns of them in its device pass."""
        return K_ASAN_FLAGS_WINDOWS if search.windows else host_pass_only(K_ASAN_FLAGS)

    def sanitizer_substitutes(self, search: ToolchainSearch) -> tuple[tuple[str, str], ...]:
        """Return acpp and the bundle's clang++ where they are; no other clang++ has SYCL."""
        acpp = search.on_path("acpp")
        bundle = bundle_compiler_pair(search)
        return ((("gcc", acpp),) if acpp else ()) + ((bundle,) if bundle else ())

    def definitions(self, search: ToolchainSearch) -> tuple[str, ...]:
        """Return none: setvars names everything find_package(IntelSYCL) reads."""
        return ()

    def settings(self, search: ToolchainSearch) -> dict[str, str]:
        """Return the compiler and the root whose setvars script a build sources."""
        compiler = self.program(search)
        root = self._root(search, compiler)
        found = {"icx_compiler": compiler} if compiler and search.windows else {}
        return found if root is None else {**found, "oneapi_root": str(root)}

    def identity(self, search: ToolchainSearch) -> str:
        """Return none: the compiler prints its own version."""
        return ""

    @staticmethod
    def _root(search: ToolchainSearch, compiler: str) -> Path | None:
        """Return the oneAPI folder that holds a setvars script, or None.

        Args:
            compiler: The path of the found compiler, or ''.
        """
        candidates = [search.configured(search.settings.oneapi_root)]
        if len(Path(compiler).parts) > K_COMPILER_DEPTH:
            candidates.append(Path(compiler).parents[K_COMPILER_DEPTH - 1])
        script = "setvars.bat" if search.windows else "setvars.sh"
        return next((root for root in candidates
                     if root is not None and search.is_file(root / script)), None)
