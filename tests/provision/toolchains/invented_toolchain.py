# invented_toolchain.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""A toolchain no build knows, for the tests that add one as a row of the table."""

from __future__ import annotations

from collections.abc import Mapping

from sushicore.provision.config import ProvisionSettings
from sushicore.provision.install_context import InstallContext
from sushicore.provision.toolchains.registry import ToolchainRow
from sushicore.provision.toolchains.sycl_toolchain import SearchFolders, setup_command
from sushicore.provision.toolchains.toolchain import OwnTools, ToolchainEnv
from sushicore.provision.toolchains.toolchain_search import ToolchainSearch


class InventedInstaller:
    """Records each install in *log* and answers *result*."""

    def __init__(self, key: str, *, result: bool = True, log: list[str] | None = None,
                 pinned_on: tuple[str, ...] = ("windows", "linux"),
                 own_tools: Mapping[str, OwnTools] | None = None, renews: bool = False,
                 loads_adapters: bool = True, opencl_processor: bool = True) -> None:
        """Declare the toolchain *key*."""
        self.key = key
        self.pinned_on = pinned_on
        self.own_tools = own_tools or {}
        self.renews = renews
        self.loads_adapters = loads_adapters
        self.opencl_processor = opencl_processor
        self._result = result
        self._log = [] if log is None else log

    def locate(self, cfg):
        """Find nothing."""
        return None

    def licences(self, ctx):
        """Name no licence."""
        return []

    def install(self, ctx: InstallContext, env: ToolchainEnv) -> bool:
        """Record the install and answer the fixed result."""
        self._log.append(self.key)
        return self._result


class InventedBuilding:
    """Answers with one compiler at a fixed path, '' for a toolchain that is not installed."""

    description = "A toolchain of the tests."
    missing_compiler = "The invented compiler is not installed."
    install_note = ""
    uses_llvm_bundle = False

    def __init__(self, name: str, *, program: str = "", identity: str = "") -> None:
        """Declare the toolchain *name* with its compiler at *program*."""
        self.name = name
        self.compilers = (f"{name}-cc", f"{name}-c++")
        self._program = program
        self._identity = identity

    def program(self, search):
        """Return the fixed path."""
        return self._program

    def compiler(self, search):
        """Return the fixed path, or the bare name."""
        return self._program or self.compilers[1]

    def is_installed(self, search):
        """Tell whether a path was given."""
        return bool(self._program)

    def install_advice(self, program):
        """Return the setup command."""
        return setup_command(program, self.name)

    def search_folders(self, search):
        """Return no folder."""
        return SearchFolders()

    def environment_script(self, search):
        """Return no script."""
        return None

    def sanitizer_flags(self, search):
        """Return no flag."""
        return ""

    def sanitizer_substitutes(self, search):
        """Return no substitute."""
        return ()

    def definitions(self, search):
        """Return no argument."""
        return ()

    def settings(self, search):
        """Return the compiler under a setting of its own."""
        return {"invented_exe": self._program} if self._program else {}

    def identity(self, search):
        """Return the fixed identity."""
        return self._identity


def invented_row(name: str, *, program: str = "", identity: str = "", result: bool = True,
                 log: list[str] | None = None,
                 own_tools: Mapping[str, OwnTools] | None = None) -> ToolchainRow:
    """Return the row of a toolchain *name*."""
    return ToolchainRow(InventedInstaller(name, result=result, log=log, own_tools=own_tools),
                        InventedBuilding(name, program=program, identity=identity))


def memory_search(files: set[str] = frozenset(), *, roots: tuple = (), on_path: dict | None = None,
                  glob: str = "", cache: dict[str, str] | None = None,
                  **settings: str) -> ToolchainSearch:
    """Return a search of a machine that holds *files* and nothing else.

    Args:
        files: The files there are, with forward slashes.
        roots: The dependency roots.
        on_path: The programs on PATH, by name.
        glob: What every glob pattern matches.
        cache: The entries of every build tree's CMake cache.
        settings: The settings of the module; the platform is Linux unless one names it.
    """
    return ToolchainSearch(ProvisionSettings(**{"platform": "linux", **settings}), roots,
                           is_file=lambda path: path.as_posix() in files,
                           which=(on_path or {}).get, first_glob=lambda _patterns: glob,
                           cached_value=lambda _tree, entry: (cache or {}).get(entry))
