# toolchain_chooser.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Lists the SYCL toolchains of a module and writes the chosen one into its local settings."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Protocol, final

from .command_surface.toolchain_service import ToolchainRequest
from .config_base import write_tool_section
from .errors import ConfigError
from .provision.toolchains.registry import DEFAULT_REGISTRY, ToolchainRegistry
from .provision.toolchains.toolchain_search import ToolchainSearch

#: The file of a module's ``cli`` folder that holds the choice.
K_LOCAL_CONFIG = "config.local.toml"


class ToolchainSettings(Protocol):
    """What the chooser reads from a module's settings."""

    cxx: str
    toolchain: str

    def toolchain_search(self, root: Path) -> ToolchainSearch:
        """Return the search over the dependency roots of the checkout at *root*."""
        ...


@final
class ToolchainChooser:
    """The service behind ``<cli> toolchain`` of every module that compiles SYCL."""

    def __init__(self, *, program: str, console: Any, load_config: Callable[[], ToolchainSettings],
                 find_root: Callable[[], Path], config_dir: Callable[[Path], Path],
                 registry: ToolchainRegistry = DEFAULT_REGISTRY,
                 write: Callable[..., Path] = write_tool_section) -> None:
        """Bind the command to one module.

        Args:
            program: The CLI's command, such as ``sb``.
            console: The CLI's console; its ``table`` lists the toolchains.
            load_config: Loads the module's settings with every layer applied.
            find_root: Finds the module's checkout.
            config_dir: Returns the folder of the settings files of a checkout.
            write: Merges a setting into a settings file and returns the file.
        """
        self._program = program
        self._console = console
        self._load = load_config
        self._find_root = find_root
        self._config_dir = config_dir
        self._registry = registry
        self._write = write

    def toolchain(self, request: ToolchainRequest) -> int:
        """List the toolchains when *request* names none, else choose the named one."""
        return self._show() if request.name is None else self._choose(request.name.strip().lower())

    def _show(self) -> int:
        """Print every toolchain, whether it is installed, and the chosen one."""
        cfg = self._load()
        search = cfg.toolchain_search(self._find_root())
        rows = []
        for row in self._registry.rows():
            installed = row.building.is_installed(search)
            rows.append(["yes" if row.name == cfg.toolchain else "", row.name,
                         "installed" if installed else "not installed", row.building.description,
                         "" if installed else row.building.install_advice(self._program)])
        self._console.table(["Chosen", "Toolchain", "Status", "Description", "Install with"], rows,
                            "SYCL toolchains")
        try:
            chosen = self._registry.building(cfg.toolchain)
        except ConfigError as error:
            self._console.error(str(error))
            return 1
        self._console.info(f"Chosen: {cfg.toolchain}. Choose another with "
                           f"`{self._program} toolchain <name>`.")
        if not chosen.is_installed(search):
            self._warn_missing(cfg.toolchain)
        self._warn_pinned(cfg)
        return 0

    def _choose(self, name: str) -> int:
        """Write *name* into the local settings, and say what still keeps a build from using it."""
        try:
            chosen = self._registry.building(name)
        except ConfigError as error:
            self._console.error(str(error))
            return 1
        root = self._find_root()
        path = self._write(
            self._config_dir(root) / K_LOCAL_CONFIG, {"toolchain": name},
            [f"# Written by `{self._program} toolchain` and `{self._program} setup`.",
             "# Safe to edit; comments are not kept."])
        self._console.success(f"The toolchain is {name}, in {path.as_posix()}.")
        cfg = self._load()
        if cfg.toolchain != name:
            self._console.warn(f"An environment variable outranks the file and still chooses "
                               f"{cfg.toolchain}.")
        if chosen.is_installed(cfg.toolchain_search(root)):
            self._console.info(f"`{self._program} build` builds with it in a tree of its own.")
        else:
            self._warn_missing(name)
            if chosen.install_note:
                self._console.info(chosen.install_note)
        self._warn_pinned(cfg)
        return 0

    def _warn_missing(self, name: str) -> None:
        """Say that *name* is not installed and what installs it."""
        advice = self._registry.building(name).install_advice(self._program)
        self._console.warn(f"{name} is not installed, so a build stops. Install it with: {advice}")

    def _warn_pinned(self, cfg: ToolchainSettings) -> None:
        """Say that the setting ``cxx`` names the compiler whatever the toolchain is."""
        if cfg.cxx:
            self._console.warn(f"The setting cxx names {cfg.cxx}, so builds compile with it "
                               "whatever the toolchain is. Remove it to follow the choice.")
