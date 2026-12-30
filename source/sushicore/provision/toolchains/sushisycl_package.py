# sushisycl_package.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Installs the package a release of SushiSYCL carries and keeps it at the pinned version."""

from __future__ import annotations

import http.client
import os
import tempfile
import typing
from collections.abc import Callable
from pathlib import Path

from sushicore.deps_fragment import Download

from ..archive_files import ArchiveError, unpack_archive
from ..download_verifier import pinned_download, pinned_version, verify_download
from ..home import search_roots
from ..install_context import InstallContext
from ..packages import downloader
from ..provision_console import ProvisionConsole
from .building.sushi_sycl import K_FOLDER, K_PACKAGE_FILE, package_root
from .driver_settings import (
    K_DRIVER_SETTINGS, DriverSettingsError, fill_driver_settings, named_driver_paths)
from .stamp import is_older_than, toolchains_dir, write_toolchain_stamp
from .toolchain_search import ToolchainSearch

#: The manifest entry that pins the package.
K_ENTRY = "sushisycl"


@typing.final
class SushiSyclPackage:
    """Finds the installed package, or downloads the pinned one below the toolchains.

    Args:
        fetch: Downloads an address into a file; the download transport of the run when None.
    """

    def __init__(self, fetch: Callable[[str, Path], None] | None = None) -> None:
        """Store the transport."""
        self._fetch = fetch

    @staticmethod
    def folder(ctx: InstallContext) -> Path:
        """Return the folder this unit writes to, installed or not."""
        return toolchains_dir(home=ctx.home) / K_FOLDER

    def is_ours(self, ctx: InstallContext) -> bool:
        """Return whether the package of *ctx* is the one of :meth:`folder`, installed or due.

        A package a person named, and one of another dependency root, are not.
        """
        search = ToolchainSearch(ctx.cfg, search_roots(home=ctx.home))
        root = package_root(search) or search.configured(ctx.cfg.sushisycl_root)
        return root is None or self._owns(ctx, root)

    def provide(self, ctx: InstallContext, console: ProvisionConsole) -> Path | None:
        """Return the folder of the package, downloading it when it is missing or outdated.

        Returns:
            None when there is none; *console* has the reason.

        Raises:
            ConfigError: No fragment pins the package for this platform.
            DigestMismatchError: The SHA-256 of the archive is not the one its entry pins.
        """
        search = ToolchainSearch(ctx.cfg, search_roots(home=ctx.home))
        found, named = package_root(search), search.configured(ctx.cfg.sushisycl_root)
        if found is None and named is not None and not self._owns(ctx, named):
            console.error(f"sushisycl_root names {named}, which holds no SushiSYCL. Correct the "
                          "setting, or remove it and run setup again.")
            return None
        if found is not None and not self._is_outdated(ctx, found):
            console.info(f"SushiSYCL already present: {found}")
            return found
        folder = self.folder(ctx)
        if ctx.dry_run:
            console.info(f"(dry-run) would download SushiSYCL into {folder}")
            return folder
        pinned = pinned_download(K_ENTRY, verifier=ctx.verifier)
        try:
            self._download(ctx, console, pinned)
        except (OSError, http.client.HTTPException, ArchiveError, DriverSettingsError) as error:
            console.error(f"SushiSYCL {pinned.version} was not installed: {error}")
            return None
        console.success(f"SushiSYCL {pinned.version} installed: {folder}")
        return folder

    def _owns(self, ctx: InstallContext, root: Path) -> bool:
        """Return whether *root* is the folder this unit writes to."""
        return root.resolve() == self.folder(ctx).resolve()

    def _is_outdated(self, ctx: InstallContext, root: Path) -> bool:
        """Return whether this unit wrote *root* from a release before the pinned one."""
        return self._owns(ctx, root) and is_older_than(
            root, pinned_version(K_ENTRY, verifier=ctx.verifier))

    def _download(self, ctx: InstallContext, console: ProvisionConsole, pinned: Download) -> None:
        """Put the *pinned* package in this unit's folder, with the tools an older one named.

        Raises:
            DigestMismatchError: The SHA-256 of the archive is not the one its entry pins.
            ArchiveError: The archive is damaged or holds no package.
            DriverSettingsError: A settings file lacks a setting.
            OSError: The archive could not be downloaded or a file written.
        """
        folder = self.folder(ctx)
        folder.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=folder.parent, prefix=f".{K_FOLDER}-") as scratch:
            archive = Path(scratch) / pinned.url.rsplit("/", 1)[-1]
            (self._fetch or downloader(console))(pinned.url, archive)
            verify_download(K_ENTRY, archive, verifier=ctx.verifier)
            tree = Path(scratch) / "tree"
            unpack_archive(archive, tree)
            if not (tree / K_PACKAGE_FILE).is_file():
                raise ArchiveError(f"{archive.name} holds no {K_PACKAGE_FILE.as_posix()}")
            write_toolchain_stamp(tree, "SushiSYCL", pinned.version)
            if (folder / K_DRIVER_SETTINGS).is_file():
                fill_driver_settings(tree, named_driver_paths(folder))
            _swap(tree, folder, Path(scratch) / "replaced")


def _swap(tree: Path, folder: Path, replaced: Path) -> None:
    """Move *tree* to *folder*, whose old content goes to *replaced* or comes back on a failure."""
    if folder.exists():
        os.replace(folder, replaced)
    try:
        os.replace(tree, folder)
    except OSError:
        if replaced.exists():
            os.replace(replaced, folder)
        raise
