# vcpkg.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The vcpkg package manager for C++ library ports."""

from __future__ import annotations

import shutil
import typing
from pathlib import Path

from sushicore.errors import CommitMismatchError
from sushicore.fragment_types import GitPin
from sushicore.proc import CommandRunner

from ..default_console import console_or_default
from .. import home as home_paths
from ..dependency_home import DEFAULT_HOME, DependencyHome
from ..git_client import GitClient, IGitClient
from ..pinned_checkout import checkout_pinned, verify_checkout
from ..process_run import provision_runner
from ..source_pins import base_git_pin
from ..target import target_of
from ..tree_removal import remove_tree
from .base import IPackageManager

if typing.TYPE_CHECKING:
    from ..config import ProvisionConfig


#: The repository the vcpkg tree is fetched from.
K_VCPKG_URL = "https://github.com/microsoft/vcpkg.git"

#: The entry of the base fragment that pins the commit of the vcpkg tree.
K_VCPKG_PIN = "vcpkg"


def _port_name(pkg: str) -> str:
    """Return a vcpkg port reference without the feature list it may carry."""
    return pkg.split("[", 1)[0]


@typing.final
class VcpkgManager(IPackageManager):
    """Installs C++ library ports (hwloc, gtest, pkgconf, …) through vcpkg."""

    name = "vcpkg"

    def __init__(self, cfg: "ProvisionConfig", runner: CommandRunner | None = None, *,
                 console: typing.Any = None, home: DependencyHome = DEFAULT_HOME,
                 git: IGitClient | None = None, pin: GitPin | None = None) -> None:
        """Store *cfg*, the runner of the vcpkg commands, and resolve the triplet to install for.

        Args:
            cfg: The provision configuration.
            runner: Runs the git, bootstrap and vcpkg commands; the provision runner on *console*
                when ``None``.
            console: The console the manager and its runner print through.
            home: The home whose roots are searched for a vcpkg tree; the deprecated default home
                when omitted.
            git: Fetches the vcpkg tree; a git client over *runner* when ``None``.
            pin: The commit the vcpkg tree must be at; the one the base fragment pins when ``None``.
        """
        console = console_or_default(console, "VcpkgManager")
        super().__init__(console=console)
        self._cfg = cfg
        self._home = home
        self._runner = runner or provision_runner(console)
        self._git = git or GitClient(runner=self._runner, console=console)
        self._pin = pin or base_git_pin(K_VCPKG_PIN)
        self._target = target_of(cfg)
        self._triplet = cfg.vcpkg_triplet or self._target.vcpkg_triplet

    def _drain(self, command: list[str], dry_run: bool) -> int:
        """Run *command*, streaming its output through the console; report a failure once."""
        return self._runner.run_drained(command, None, dry_run=dry_run, check=True)

    def _root(self) -> Path:
        """Return the configured vcpkg root, else the tree a dependency root already holds."""
        root = self._cfg.expand(self._cfg.vcpkg_root) if self._cfg.vcpkg_root else ""
        if root:
            return Path(root)
        return home_paths.found_vcpkg_dir(home=self._home)

    def _exe(self) -> Path:
        """Return the path of the vcpkg executable under this manager's root."""
        return self._root() / self._target.vcpkg_executable

    def available(self) -> bool:
        """Report whether the vcpkg executable exists, locally or on PATH."""
        return self._exe().is_file() or shutil.which("vcpkg") is not None

    def ensure_bootstrapped(self, dry_run: bool) -> bool:
        """Fetch vcpkg at its pinned commit and bootstrap it into its root if not already present.

        A tree whose HEAD is not the pinned commit is reported as one error and not bootstrapped.
        """
        root = self._root()
        if self._exe().is_file():
            return True
        self._console.info(f"vcpkg not found; bootstrapping into {root} ...")
        try:
            if not self._fetched(root, dry_run):
                return False
        except CommitMismatchError as error:
            self._console.error(str(error))
            return False
        rc = self._target.bootstrap_vcpkg(root, self._drain, dry_run)
        return rc == 0 or dry_run

    def _fetched(self, root: Path, dry_run: bool) -> bool:
        """Report whether *root* holds the pinned vcpkg commit, fetching it when there is no clone.

        Raises:
            CommitMismatchError: The tree at *root* is at another commit.
        """
        if (root / ".git").is_dir():
            if not dry_run:
                verify_checkout(self._git, root, self._pin)
            return True
        if root.exists():
            self._console.info(f"Removing stale directory {root} before cloning ...")
            if not dry_run:
                remove_tree(root)
        fetched = checkout_pinned(self._git, K_VCPKG_URL, self._pin, root, dry_run, shallow=False)
        return fetched or dry_run

    def is_installed(self, pkg: str) -> bool:
        """Report whether *pkg*'s port is listed as installed for this triplet."""
        if not self.available():
            return False
        exe = self._exe() if self._exe().is_file() else Path("vcpkg")
        try:
            code, output, _error = self._runner.capture(
                [str(exe), "list", "--triplet", self._triplet])
        except OSError:
            return False
        return code == 0 and _port_name(pkg).lower() in output.lower()

    def install(self, pkgs: list[str], dry_run: bool) -> bool:
        """Bootstrap vcpkg if needed, then install *pkgs* for this triplet."""
        if not pkgs:
            return True
        if not self.ensure_bootstrapped(dry_run):
            self._console.error("vcpkg bootstrap failed.")
            return False
        exe = self._exe()
        ports = [f"{p}:{self._triplet}" for p in pkgs]
        rc = self._drain([str(exe), "install", *ports], dry_run)
        return rc == 0

    def remove(self, pkgs: list[str], dry_run: bool) -> bool:
        """Remove *pkgs* for this triplet, when the vcpkg executable exists."""
        if not pkgs:
            return True
        exe = self._exe()
        if not exe.is_file():
            self._console.warn("vcpkg not found; skipping port removal.")
            return True
        ports = [f"{p}:{self._triplet}" for p in pkgs]
        rc = self._drain([str(exe), "remove", *ports], dry_run)
        return rc == 0
