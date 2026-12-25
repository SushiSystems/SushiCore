# adaptive_cpp.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Describes building with AdaptiveCpp, whose driver is acpp."""

from __future__ import annotations

from pathlib import Path
from typing import final

from ..sycl_toolchain import EnvironmentScript, SearchFolders, setup_command
from ..toolchain_search import ToolchainSearch
from .sanitizer_flags import K_ASAN_FLAGS

#: The folder AdaptiveCpp is installed under.
K_FOLDER = "adaptivecpp"

#: The file names its driver has, the Windows launcher first.
K_LAUNCHERS = ("acpp.bat", "acpp")


@final
class AdaptiveCppBuilding:
    """Answers for AdaptiveCpp."""

    name = "adaptivecpp"
    description = "Secondary, vendor-neutral, smallest. AdaptiveCpp (acpp)."
    # acpp is C++-only, so the C slot holds a plain C compiler a C++ project never runs.
    compilers = ("gcc", "acpp")
    missing_compiler = "AdaptiveCpp (acpp) is not installed."
    install_note = ""
    uses_llvm_bundle = False

    def program(self, search: ToolchainSearch) -> str:
        """Return the configured acpp, else the installed one, else the one on PATH."""
        return self._own_program(search) or search.on_path("acpp")

    def compiler(self, search: ToolchainSearch) -> str:
        """Return acpp."""
        return self.program(search) or self.compilers[1]

    def is_installed(self, search: ToolchainSearch) -> bool:
        """Tell whether acpp is configured, installed or on PATH."""
        return bool(self.program(search))

    def install_advice(self, program: str) -> str:
        """Return the setup command of *program*."""
        return setup_command(program, self.name)

    def search_folders(self, search: ToolchainSearch) -> SearchFolders:
        """Return the folders of an acpp that is not on PATH by itself."""
        acpp = self._own_program(search)
        if not acpp:
            return SearchFolders()
        folder = Path(acpp).parent
        return SearchFolders(programs=(str(folder),), libraries=(str(folder.parent / "lib"),))

    def environment_script(self, search: ToolchainSearch) -> EnvironmentScript | None:
        """Return none: its programs need folders on the paths and no script."""
        return None

    def sanitizer_flags(self, search: ToolchainSearch) -> str:
        """Return the plain flags on every platform: acpp has no device pass to keep them from."""
        return K_ASAN_FLAGS

    def sanitizer_substitutes(self, search: ToolchainSearch) -> tuple[tuple[str, str], ...]:
        """Return none: its own compiler sanitizes."""
        return ()

    def definitions(self, search: ToolchainSearch) -> tuple[str, ...]:
        """Return none: find_package(AdaptiveCpp) follows the compiler."""
        return ()

    def settings(self, search: ToolchainSearch) -> dict[str, str]:
        """Return the path of an acpp that is configured or installed."""
        acpp = self._own_program(search)
        return {"acpp_exe": acpp} if acpp else {}

    def identity(self, search: ToolchainSearch) -> str:
        """Return none: acpp prints its own version."""
        return ""

    def _own_program(self, search: ToolchainSearch) -> str:
        """Return the configured acpp, else the installed one, else ''."""
        pinned = search.configured(search.settings.acpp_exe)
        if pinned is not None and search.is_file(pinned):
            return str(pinned)
        for launcher in K_LAUNCHERS:
            relative = Path("bin") / launcher
            root = search.installed((K_FOLDER,), relative)
            if root is not None:
                return str(root / relative)
        return ""
