# nvidia_tools.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Fetches the three files of CUDA that SushiSYCL compiles for NVIDIA GPUs with."""

from __future__ import annotations

import http.client
import tempfile
import typing
from collections.abc import Callable
from pathlib import Path

from ..archive_files import ArchiveError, unpack_files
from ..dependency_home import DependencyHome
from ..download_verifier import pinned_download, pinned_version, verify_download
from ..install_context import InstallContext
from ..licence_consent import Licence, is_accepted
from ..nvidia_licence import K_CUDA_LICENCE
from ..packages import downloader
from ..provision_console import ProvisionConsole
from ..target import target_of
from .stamp import is_older_than, toolchains_dir, write_toolchain_stamp

#: The maker whose GPUs the files compile for, as a device names it.
K_MAKER = "nvidia"

#: The folder the files are kept in, below the toolchains, laid out like a CUDA toolkit.
K_FOLDER = "nvidia-tools"

#: What fetching the files takes, as a table says it.
K_COST = "about 130 MB from NVIDIA, of which 22 MB are kept"

#: The manifest entry that pins NVIDIA's compiler archive, whose version the folder is stamped with.
K_COMPILER_ENTRY = "cuda-nvcc"

#: The manifest entry that pins the archive of the CUDA driver's header.
K_HEADER_ENTRY = "cuda-cudart"


def tools_root(home: DependencyHome) -> Path:
    """Return the folder of the files below *home*, installed or not."""
    return toolchains_dir(home=home) / K_FOLDER


def tool_files(assembler: str) -> dict[str, tuple[str, ...]]:
    """Return the files taken from the archive of each manifest entry.

    Args:
        assembler: The file name of ``ptxas`` on the platform.
    """
    return {K_COMPILER_ENTRY: (f"bin/{assembler}", "nvvm/libdevice/libdevice.10.bc"),
            K_HEADER_ENTRY: ("include/cuda.h",)}


@typing.final
class NvidiaTools:
    """Provides the files to a run that compiles for an NVIDIA GPU.

    Args:
        fetch: Downloads an address into a file; the download transport of the run when None.
    """

    def __init__(self, fetch: Callable[[str, Path], None] | None = None) -> None:
        """Store the transport."""
        self._fetch = fetch

    def licences(self, ctx: InstallContext) -> list[Licence]:
        """Return NVIDIA's licence when *ctx* downloads the files, else none."""
        return [K_CUDA_LICENCE] if self._is_due(ctx) else []

    def provide(self, ctx: InstallContext, console: ProvisionConsole) -> Path | None:
        """Return the folder of the files, downloading them when they are missing or outdated.

        A failure is said on *console* and leaves an older folder in use.

        Returns:
            None when no GPU of NVIDIA is compiled for, on a dry run and when nothing is there.
        """
        if K_MAKER not in ctx.devices.makers():
            return None
        root = tools_root(ctx.home)
        if not self._is_due(ctx):
            return root
        if ctx.dry_run:
            console.info(f"(dry-run) would download NVIDIA's ptxas and libdevice into {root}")
            return None
        if not is_accepted(ctx.consent, K_CUDA_LICENCE):
            self._warn(ctx, console, f"they need consent to {K_CUDA_LICENCE.name}: "
                                     f"{K_CUDA_LICENCE.link}")
        else:
            try:
                self._install(ctx, console, root)
            except (OSError, http.client.HTTPException, ArchiveError) as error:
                self._warn(ctx, console, str(error))
        return root if self._is_complete(ctx, root) else None

    def _is_due(self, ctx: InstallContext) -> bool:
        """Return whether *ctx* compiles for an NVIDIA GPU and lacks the pinned files."""
        if K_MAKER not in ctx.devices.makers():
            return False
        root = tools_root(ctx.home)
        return not self._is_complete(ctx, root) or is_older_than(
            root, pinned_version(K_COMPILER_ENTRY, verifier=ctx.verifier))

    @staticmethod
    def _files(ctx: InstallContext) -> dict[str, tuple[str, ...]]:
        """Return the files of each manifest entry for the platform of *ctx*."""
        return tool_files(target_of(ctx.cfg).ptxas_executable)

    def _is_complete(self, ctx: InstallContext, root: Path) -> bool:
        """Return whether every file is below *root*."""
        return all((root / name).is_file() for names in self._files(ctx).values() for name in names)

    def _install(self, ctx: InstallContext, console: ProvisionConsole, root: Path) -> None:
        """Download the archive of each entry and keep the files named in it under *root*.

        Raises:
            ConfigError: No fragment pins an archive for this platform.
            DigestMismatchError: The SHA-256 of an archive is not the one its entry pins.
            ArchiveError: An archive is damaged or lacks a file.
            OSError: An archive could not be downloaded or a file written.
        """
        fetch = self._fetch or downloader(console)
        root.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=root.parent, prefix=f".{K_FOLDER}-") as scratch:
            tree = Path(scratch) / "tree"
            for entry, names in self._files(ctx).items():
                pinned = pinned_download(entry, verifier=ctx.verifier)
                archive = Path(scratch) / pinned.url.rsplit("/", 1)[-1]
                fetch(pinned.url, archive)
                verify_download(entry, archive, verifier=ctx.verifier)
                unpack_files(archive, {name: tree / name for name in names})
                archive.unlink()
            for names in self._files(ctx).values():
                for name in names:
                    (root / name).parent.mkdir(parents=True, exist_ok=True)
                    (tree / name).replace(root / name)
        version = pinned_download(K_COMPILER_ENTRY, verifier=ctx.verifier).version
        write_toolchain_stamp(root, "NVIDIA", version)
        console.success(f"NVIDIA's ptxas and libdevice {version} installed: {root}")

    @staticmethod
    def _warn(ctx: InstallContext, console: ProvisionConsole, reason: str) -> None:
        """Say on *console* and in the run's warnings that the files are missing, and why."""
        message = (f"NVIDIA's ptxas and libdevice were not installed, and SushiSYCL compiles for no "
                   f"NVIDIA GPU without them: {reason}")
        console.error(message)
        ctx.warnings.append(message)
