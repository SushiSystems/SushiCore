# intel_llvm.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Installs the pinned intel/llvm SYCL bundle (clang++ -fsycl)."""

from __future__ import annotations

import shutil
import tempfile
import typing
from collections.abc import Mapping
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from types import MappingProxyType
from typing import Any, Callable

from sushicore.deps_fragment import Download
from sushicore.errors import ConfigError, DigestMismatchError

from ..archive_files import unpack_archive
from ..default_console import console_or_default
from ..download_checking import DownloadChecking
from ..dependency_home import DEFAULT_HOME, DependencyHome
from ..download_verifier import pinned_download, verify_download
from ..install_location import ToolkitInstall
from ..licence_consent import Licence
from ..packages import downloader
from ..install_context import InstallContext
from ..target import target_of
from .compiler_identity import read_intel_llvm_commit
from .stamp import (
    has_sanitizer_runtime, read_toolchain_stamp, toolchains_dir, write_toolchain_stamp)
from .toolchain import OwnTools, ToolchainEnv
from .toolchain_licence import (
    LicenceTextError, bundled_licence, fetch_licence, install_licence, licence_path,
    llvm_licence_url)

if typing.TYPE_CHECKING:
    from ..config import ProvisionConfig

__all__ = ["INTEL_LLVM", "IntelLlvmToolchain", "install_intel_llvm"]


@typing.final
class IntelLlvmToolchain:
    """The intel/llvm SYCL bundle, whose clang++ compiles SushiSYCL's sources as well."""

    key = "intel-llvm"
    pinned_on = ("windows", "linux")
    own_tools: Mapping[str, OwnTools] = MappingProxyType({})
    renews = False
    loads_adapters = True
    opencl_processor = True

    def __init__(self, *, home: DependencyHome = DEFAULT_HOME) -> None:
        """Bind the home :meth:`locate` reads; :meth:`install` reads the home of its context.

        Args:
            home: The home whose toolchains folder is searched; the deprecated default home when omitted.
        """
        self._home = home

    def locate(self, cfg: "ProvisionConfig") -> ToolkitInstall | None:
        """Return the bundle under the toolchains folder, or None when its compiler is absent."""
        root = toolchains_dir(home=self._home) / "llvm-sycl"
        if not (root / "bin" / target_of(cfg).clang_executable).is_file():
            return None
        return ToolkitInstall(root=root, version=read_toolchain_stamp(root).get("tag"))

    def licences(self, ctx: InstallContext) -> list[Licence]:
        """Return no licence; the bundle is downloaded without a consent prompt."""
        return []

    def install(self, ctx: InstallContext, env: ToolchainEnv) -> bool:
        """Install the bundle, record ``llvm_root`` in *ctx* and warn when it is missing.

        Returns:
            True; a missing bundle only leaves the toolchain unavailable.
        """
        llvm = install_intel_llvm(
            ctx.cfg, ctx.dry_run, refresh=ctx.refresh_toolchains,
            refresh_command=ctx.refresh_command, console=env.console, home=ctx.home,
            verifier=ctx.verifier)
        if llvm:
            ctx.resolved_paths["llvm_root"] = llvm
        else:
            env.console.warn("intel/llvm bundle not installed; the intel-llvm "
                             "toolchain will be unavailable.")
        return True


INTEL_LLVM = IntelLlvmToolchain()


def install_intel_llvm(cfg: "ProvisionConfig", dry_run: bool,
                       refresh: bool = False, refresh_command: str = "", *,
                       console: Any = None,
                       pin: Callable[[str], Download] | None = None,
                       fetch: Callable[[str, Path], None] | None = None,
                       home: DependencyHome | None = None,
                       verifier: DownloadChecking | None = None,
                       commit_reader: Callable[[Path], str | None] | None = None) -> str | None:
    """Install the intel/llvm SYCL bundle and LLVM's licence text; return its root, or None.

    Every run that returns a root outside a dry run leaves LLVM's licence text under it, or warns
    once why it could not; a missing text never fails the install.

    Args:
        refresh: Re-download over an existing install.
        home: The home whose toolchains folder receives the bundle; the default home when ``None``.
        verifier: Checks the download; the deprecated default slot's when ``None``.
        pin: Maps an entry name to its pinned download; the bound verifier's when ``None``.
        commit_reader: Names the intel/llvm commit a compiler was built from, read for an install
            whose stamp records no tag; :func:`read_intel_llvm_commit` when ``None``.

    Raises DigestMismatchError when the SHA-256 differs from its manifest entry, and ConfigError
    when no fragment pins the download for this platform.
    """
    console = console_or_default(console, "install_intel_llvm")
    root = toolchains_dir(home=home) / "llvm-sycl"
    clang = root / "bin" / target_of(cfg).clang_executable
    fetch = fetch or downloader(console)
    bundle = _install_bundle(cfg, dry_run, refresh, refresh_command, console=console, root=root,
                             pin=pin, fetch=fetch, verifier=verifier)
    if bundle is None:
        return None
    if not dry_run:
        _ensure_llvm_licence(root, bundle.tag, clang, fetch,
                             commit_reader or read_intel_llvm_commit, console)
    return str(root)


@typing.final
@dataclass(frozen=True, slots=True)
class _Bundle:
    """A usable bundle the install decision settled on."""

    tag: str | None  #: The intel/llvm tag the bundle is at, or None when its stamp records none.


def _install_bundle(cfg: "ProvisionConfig", dry_run: bool, refresh: bool, refresh_command: str, *,
                    console: Any, root: Path, pin: Callable[[str], Download] | None,
                    fetch: Callable[[str, Path], None],
                    verifier: DownloadChecking | None) -> _Bundle | None:
    """Keep, refresh or download the bundle at *root*; return what is there, or None on failure."""
    target = target_of(cfg)
    clang = root / "bin" / target.clang_executable
    asset = target.intel_llvm_asset

    if clang.is_file() and not refresh:
        tag = read_toolchain_stamp(root).get("tag")
        known = tag or "an unrecorded release"
        console.info(f"intel/llvm bundle already present ({known}): {root}")
        if not has_sanitizer_runtime(root):
            console.warn(
                "This bundle ships no compiler-rt sanitizer runtimes, so "
                "a sanitizer build cannot link. Current bundles do carry "
                f"them — run [cmd]{refresh_command or 'setup with the refresh option'}[/cmd] "
                "to replace it. (A newer bundle is the fix; a separate LLVM "
                "install is not.)")
        return _Bundle(tag)

    if dry_run:
        verb = "would refresh" if clang.is_file() else "would download"
        console.info(f"(dry-run) {verb} intel/llvm '{asset}' at {root}")
        return _Bundle(None)

    pinned = (pin or partial(pinned_download, verifier=verifier))("intel-llvm")
    tag, url = pinned.version, pinned.url

    if refresh and clang.is_file():
        current = read_toolchain_stamp(root).get("tag")
        if current == tag:
            console.info(f"intel/llvm bundle is already {tag}; nothing to refresh.")
            return _Bundle(tag)
        console.info(f"Refreshing intel/llvm bundle: {current or 'unrecorded'} -> {tag}")

    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / asset
        try:
            console.info(f"Downloading intel/llvm SYCL bundle {tag} (~300-500 MB) ...")
            fetch(url, archive)
            verify_download("intel-llvm", archive, verifier=verifier)
            _extract_tar_gz(archive, root)
        except (DigestMismatchError, ConfigError):
            raise
        except Exception as exc:
            console.error(f"intel/llvm bundle install failed: {exc}")
            # Only wipe a tree this call was creating; a refresh leaves the prior install intact.
            if not refresh:
                shutil.rmtree(root, ignore_errors=True)
            return None

    if clang.is_file():
        write_toolchain_stamp(root, "intel/llvm", tag)
        console.success(f"intel/llvm bundle installed ({tag}): {root}")
        if not has_sanitizer_runtime(root):
            console.warn("This bundle ships no compiler-rt sanitizer runtimes; "
                         "`sr build --type asan` will not link against it.")
        return _Bundle(tag)
    console.error(f"intel/llvm bundle extracted but {clang.name} is missing.")
    return None


def _ensure_llvm_licence(root: Path, tag: str | None, clang: Path,
                         fetch: Callable[[str, Path], None],
                         commit_reader: Callable[[Path], str | None], console: Any) -> None:
    """Leave LLVM's licence text under *root*, or warn once why it is not there.

    Args:
        tag: The intel/llvm tag the bundle is at, or None when its stamp records none.
        clang: The bundle's compiler, asked for its commit when *tag* is None and a fetch is due.
    """
    if licence_path(root, "llvm").is_file():
        return
    try:
        _install_llvm_licence(root, tag, clang, fetch, commit_reader)
    except LicenceTextError as exc:
        console.warn(f"LLVM licence text not installed under {root}: {exc}")


def _licence_ref(tag: str | None, clang: Path,
                 commit_reader: Callable[[Path], str | None]) -> str | None:
    """Return the intel/llvm ref LLVM's licence text is fetched at: *tag*, else *clang*'s commit."""
    return tag or commit_reader(clang)


def _install_llvm_licence(root: Path, tag: str | None, clang: Path,
                          fetch: Callable[[str, Path], None],
                          commit_reader: Callable[[Path], str | None]) -> None:
    """Install LLVM's licence text under *root*, from the bundle when it carries one, else fetched.

    Args:
        fetch: Downloads the text, at the ref :func:`_licence_ref` decides, to a file.

    Raises:
        LicenceTextError: No source yields a valid text, or no ref names one to fetch.
    """
    bundled = bundled_licence(root)
    if bundled is not None:
        install_licence(root, "llvm", bundled)
        return
    ref = _licence_ref(tag, clang, commit_reader)
    if ref is None:
        raise LicenceTextError(
            "the bundle's stamp records no tag and its compiler names no intel/llvm commit")
    with tempfile.TemporaryDirectory() as scratch:
        text = Path(scratch) / "LLVM_LICENSE.TXT"
        fetch_licence(root, "llvm", llvm_licence_url(ref), text, fetch)


def _extract_tar_gz(archive: Path, dest: Path) -> None:
    """Extract *archive* into *dest*, collapsing a single top-level wrapper directory.

    Args:
        archive: A ``.tar.gz`` archive.
        dest: Directory to receive the archive's contents at its root.
    """
    dest.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as staging:
        stage = Path(staging)
        unpack_archive(archive, stage)
        entries = list(stage.iterdir())
        srcroot = entries[0] if len(entries) == 1 and entries[0].is_dir() else stage
        for item in srcroot.iterdir():
            target = dest / item.name
            if target.exists():
                shutil.rmtree(target) if target.is_dir() else target.unlink()
            shutil.move(str(item), str(target))
