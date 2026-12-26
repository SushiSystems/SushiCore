# adapter_builder.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Fetches, configures and builds one GPU backend's Unified Runtime adapter."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import typing
from pathlib import Path

from sushicore.errors import CommitMismatchError
from sushicore.fragment_types import GitPin

from ..default_console import console_or_default
from .. import home as home_paths
from ..dependency_home import DEFAULT_HOME, DependencyHome
from ..git_client import GitClient, IGitClient
from ..pinned_checkout import verify_checkout
from ..process_run import provision_runner
from ..source_pins import base_git_pin
from ..target import ITarget, target_of
from ..tree_removal import discard_tree
from ..toolchains.stamp import record_toolchain_adapter, toolchain_adapter_commit
from ..toolchains.toolchain_licence import (
    LICENCE_FILE, LicenceTextError, install_licence, licence_path)
from .adapter_builder_compat import renamed_attribute

if typing.TYPE_CHECKING:
    from .backend import GpuBackendSpec, ToolkitInstall
    from ..config import ProvisionConfig

_log = logging.getLogger(__name__)

#: Commit characters used in directory names under the work root.
_COMMIT_PREFIX_LENGTH = 8

#: Exceptions a failing filesystem or stamp read can raise; caught in :meth:`AdapterBuilder.build`.
_RECOVERABLE_ERRORS = (OSError, ValueError, TypeError, UnicodeError, json.JSONDecodeError)

_UR_REPO_URL = "https://github.com/intel/llvm.git"

#: Each licence text the sparse checkout of intel/llvm holds, by component, relative to it.
_CHECKOUT_LICENCES = {
    "llvm": Path("llvm") / LICENCE_FILE,
    "unified-runtime": Path("unified-runtime") / LICENCE_FILE,
}

#: Each licence text the configure step's fetched dependencies hold, by component.
_FETCHED_LICENCES = {
    "unified-memory-framework": Path("unified-memory-framework-src") / LICENCE_FILE,
}

#: Every component whose licence text the adapter build installs under the toolchain root.
_LICENCE_COMPONENTS = (*_CHECKOUT_LICENCES, *_FETCHED_LICENCES)

#: The paths of intel/llvm the sparse checkout holds: the runtime sources and LLVM's licence text.
_UR_SPARSE_PATHS = ("/unified-runtime/", "/" + _CHECKOUT_LICENCES["llvm"].as_posix())

#: The entry of the base fragment that pins the intel/llvm commit the adapters are built from.
K_UR_PIN = "unified-runtime"

#: Hex characters of the patch digest kept in a toolchain stamp key.
_PATCH_DIGEST_LENGTH = 12


@typing.runtime_checkable
class BuildStepExecutor(typing.Protocol):
    """Runs one command and reports its exit code."""

    def run(self, argv: list[str], cwd: Path | None,
             env: dict[str, str] | None) -> int:
        """Run *argv* in *cwd* under *env* and return its exit code."""
        ...


@typing.final
class SubprocessBuildStepExecutor:
    """Runs a command through the shared runner, streaming its output to the console.

    Args:
        console: The console the output is streamed to.
    """

    def __init__(self, console: typing.Any = None) -> None:
        """Keep the console the runner prints through."""
        console = console_or_default(console, "SubprocessBuildStepExecutor")
        self._console = console

    def run(self, argv: list[str], cwd: Path | None,
             env: dict[str, str] | None) -> int:
        """Run *argv*, handing each output line to the console, and return the exit code."""
        return provision_runner(self._console).run_drained(argv, cwd, env)


def __getattr__(name: str) -> object:
    """Return a removed runner name as the name that replaced it, with a deprecation warning."""
    return renamed_attribute(globals(), name)


def _default_work_root(home: DependencyHome) -> Path:
    """Return a short build directory under the dependency tree of *home*."""
    return home_paths.root(home=home) / "ur"


def default_patches_dir() -> Path:
    """Return the folder that ships the adapter patches as package data."""
    return Path(__file__).parent / "patches"


def _adapters_present(toolchain_root: Path, spec: "GpuBackendSpec",
                      target: ITarget) -> bool:
    """Report whether every one of *spec*'s adapter binaries already exists."""
    target_dir = toolchain_root / target.adapter_install_subdir
    for base_name in spec.adapter_binaries:
        for pattern in target.adapter_binary_patterns(base_name):
            if not sorted(target_dir.glob(pattern)):
                return False
    return True


def _licences_present(toolchain_root: Path) -> bool:
    """Report whether every licence text the adapter build installs is under *toolchain_root*."""
    return all(licence_path(toolchain_root, component).is_file()
               for component in _LICENCE_COMPONENTS)


def _checkout_complete(src_dir: Path) -> bool:
    """Report whether *src_dir* holds the runtime sources and every checkout licence text."""
    return (src_dir / "unified-runtime").is_dir() and all(
        (src_dir / relative).is_file() for relative in _CHECKOUT_LICENCES.values())


@typing.final
class AdapterBuilder:
    """Builds one vendor's Unified Runtime adapter into a toolchain tree."""

    def __init__(self, cfg: "ProvisionConfig", runner: BuildStepExecutor,
                 console: typing.Any = None, work_root: Path | None = None,
                 environment: typing.Callable[["ProvisionConfig"], dict[str, str]] | None = None,
                 replace: typing.Callable[[Path, Path], None] = os.replace,
                 unlink: typing.Callable[[Path], None] = Path.unlink,
                 log: logging.Logger = _log, patches_dir: Path | None = None, *,
                 home: DependencyHome = DEFAULT_HOME, git: IGitClient | None = None,
                 pin: GitPin | None = None) -> None:
        """Hold what the build reads and runs through.

        Args:
            cfg: Resolved configuration; selects the platform's tools and file mapping.
            runner: Runs the fetch, configure and build commands.
            console: The console the build reports through.
            work_root: Scratch directory for sources and build trees; a short path under the
                shared dependency tree when ``None``.
            environment: Returns the environment the build subprocesses run under; a vcvars64
                snapshot on Windows and the current environment elsewhere when ``None``. Called
                at most once per builder.
            replace: Moves a built binary into the toolchain tree.
            unlink: Deletes a file.
            log: The logger the build writes to.
            patches_dir: The folder the adapter patches are read from; the packaged one when ``None``.
            home: The home whose dependency tree holds the default work root; the deprecated
                default home when omitted.
            git: Reads the HEAD of the fetched sources; a git client on *console* when ``None``.
            pin: The intel/llvm commit the sources must be at; the one the base fragment pins when
                ``None``.
        """
        self.cfg = cfg
        self.runner = runner
        self.console = console_or_default(console, "AdapterBuilder")
        self.work_root = _default_work_root(home) if work_root is None else work_root
        self.environment = environment
        self.replace = replace
        self.unlink = unlink
        self.log = log
        self.patches_dir = default_patches_dir() if patches_dir is None else patches_dir
        self._cached_environment: dict[str, str] | None = None
        self.git = git or GitClient(console=self.console)
        self.pin = pin or base_git_pin(K_UR_PIN)

    def build(self, spec: "GpuBackendSpec", install: "ToolkitInstall",
             toolchain_root: Path, commit: str, dry_run: bool) -> bool:
        """Build *spec*'s adapter at *commit* into *toolchain_root*.

        Skips the build when the toolchain stamp already records this commit
        for this vendor and every mapped binary is present. Any failing step
        is reported and returns False without changing *toolchain_root*. A *commit* other than the
        pinned one, or sources that end at another commit, is one error and returns False.
        """
        try:
            return self._build(spec, install, toolchain_root, commit, dry_run)
        except CommitMismatchError as exc:
            self.console.error(str(exc))
            return False
        except _RECOVERABLE_ERRORS as exc:
            self.console.warn(f"{spec.vendor} adapter build failed: {exc}")
            return False

    def _build(self, spec: "GpuBackendSpec", install: "ToolkitInstall",
              toolchain_root: Path, commit: str, dry_run: bool) -> bool:
        """Run the build steps proper, with recoverable errors left to the caller."""
        patches = [self.patches_dir / name for name in spec.adapter_patches]
        stamp_key = self._stamp_key(commit, patches)
        stamped = toolchain_adapter_commit(toolchain_root, spec.vendor)
        if (stamped == stamp_key and _adapters_present(toolchain_root, spec, target_of(self.cfg))
                and _licences_present(toolchain_root)):
            self.console.info(f"{spec.vendor} adapter already built for {commit[:12]}.")
            return True

        if dry_run:
            self.console.info(f"(dry-run) would build {spec.vendor} adapter at {commit[:12]}")
            return True

        if not target_of(self.cfg).work_root_fits(self.work_root, self.console.warn):
            return False

        if commit.lower() != self.pin.commit:
            raise CommitMismatchError(
                "The installed intel/llvm compiler", self.pin.commit, commit.lower())
        env = self._environment()
        short_commit = commit[:_COMMIT_PREFIX_LENGTH]
        src_dir = self.work_root / f"s-{short_commit}"
        build_dir = self.work_root / f"{spec.vendor}-{short_commit}"

        if not self._fetch_sources(src_dir, commit, env):
            return False
        self._verify_sources(src_dir)
        if not self._apply_patches(patches, src_dir, env):
            return False
        if not self._configure(spec, install, src_dir, build_dir, commit, env,
                               toolchain_root):
            return False
        if not self._build_target(spec, build_dir, env):
            return False

        staged = self._stage_binaries(spec, build_dir)
        if staged is None:
            return False
        if not self._install_licences(toolchain_root, src_dir, commit):
            shutil.rmtree(self.work_root / f"{spec.vendor}-stage", ignore_errors=True)
            return False

        staging_dir = self.work_root / f"{spec.vendor}-stage"
        try:
            installed = self._install_binaries(toolchain_root, staged)
        finally:
            shutil.rmtree(staging_dir, ignore_errors=True)
        if not installed:
            return False
        record_toolchain_adapter(toolchain_root, spec.vendor, stamp_key)
        self.console.success(f"{spec.vendor} adapter built for {commit[:12]}.")
        return True

    def _licence_sources(self, src_dir: Path, commit: str) -> dict[str, Path]:
        """Return each component's licence file in the source trees this build reads."""
        fetched = self.work_root / f"d-{commit[:_COMMIT_PREFIX_LENGTH]}"
        sources = {component: src_dir / relative
                   for component, relative in _CHECKOUT_LICENCES.items()}
        sources.update({component: fetched / relative
                        for component, relative in _FETCHED_LICENCES.items()})
        return sources

    def _install_licences(self, toolchain_root: Path, src_dir: Path, commit: str) -> bool:
        """Install every component's licence text from the build's sources, or report why not."""
        for component, source in self._licence_sources(src_dir, commit).items():
            try:
                install_licence(toolchain_root, component, source)
            except LicenceTextError as exc:
                self.console.warn(f"The adapter is not installed: {exc}")
                return False
        return True

    def _environment(self) -> dict[str, str]:
        """Return the build environment, computed once and reused for this instance."""
        if self._cached_environment is None:
            self._cached_environment = (
                self.environment(self.cfg) if self.environment is not None
                else target_of(self.cfg).adapter_build_environment(self.cfg, self.console))
        return self._cached_environment

    def _fetch_sources(self, src_dir: Path, commit: str,
                       env: dict[str, str]) -> bool:
        """Sparse-checkout the paths of :data:`_UR_SPARSE_PATHS` at *commit* into *src_dir*.

        A reused checkout that lacks one of those paths has its sparse set widened in place.
        """
        if _checkout_complete(src_dir):
            return True
        sparse_set = ["git", "sparse-checkout", "set", "--no-cone", *_UR_SPARSE_PATHS]
        if (src_dir / "unified-runtime").is_dir():
            steps = [sparse_set]
        else:
            src_dir.mkdir(parents=True, exist_ok=True)
            steps = [
                ["git", "init"],
                ["git", "remote", "add", "origin", _UR_REPO_URL],
                sparse_set,
                ["git", "fetch", "--depth", "1", "--filter=blob:none", "origin", commit],
                ["git", "checkout", "FETCH_HEAD"],
            ]
        for argv in steps:
            if self._run(argv, src_dir, env) != 0:
                self.console.warn(f"Fetching unified-runtime sources failed at: {argv}")
                discard_tree(src_dir)
                return False
        return True

    def _verify_sources(self, src_dir: Path) -> None:
        """Check that the HEAD of *src_dir* is the pinned commit and remove the sources when not.

        Raises:
            CommitMismatchError: HEAD is another commit, or git could not read it.
        """
        try:
            verify_checkout(self.git, src_dir, self.pin)
        except CommitMismatchError:
            discard_tree(src_dir)
            raise

    @staticmethod
    def _stamp_key(commit: str, patches: list[Path]) -> str:
        """Return *commit* alone, or *commit* with a short digest of the *patches* contents."""
        if not patches:
            return commit
        digest = hashlib.sha256()
        for patch in patches:
            digest.update(patch.read_bytes())
        return f"{commit}+p{digest.hexdigest()[:_PATCH_DIGEST_LENGTH]}"

    def _apply_patches(self, patches: list[Path], src_dir: Path,
                       env: dict[str, str]) -> bool:
        """Apply each of *patches* to *src_dir*, skipping one a reused source already holds."""
        for patch in patches:
            if self._run(["git", "apply", "--reverse", "--check", str(patch)], src_dir, env) == 0:
                continue
            if self._run(["git", "apply", str(patch)], src_dir, env) != 0:
                self.console.warn(f"Applying {patch.name} to the unified-runtime sources failed.")
                return False
        return True

    def _configure(self, spec: "GpuBackendSpec", install: "ToolkitInstall",
                   src_dir: Path, build_dir: Path, commit: str,
                   env: dict[str, str], toolchain_root: Path) -> bool:
        """Configure the unified-runtime CMake build for *spec*'s adapter.

        On Windows the build compiles with the toolchain's own ``clang-cl`` and
        links with its ``lld-link``, under the vcvars environment for the headers.
        """
        cmake = self.cfg.expand(self.cfg.cmake_exe) or "cmake"
        argv = [
            cmake,
            "-S", str(src_dir / "unified-runtime"),
            "-B", str(build_dir),
            "-G", "Ninja",
            "-DCMAKE_BUILD_TYPE=Release",
        ]
        argv += target_of(self.cfg).adapter_compiler_args(toolchain_root)
        ninja = self.cfg.expand(self.cfg.ninja_exe)
        if ninja:
            argv.append(f"-DCMAKE_MAKE_PROGRAM={ninja}")
        argv += [
            f"-D{spec.adapter_option}=ON",
            "-DUR_BUILD_TESTS=OFF",
            "-DUR_BUILD_EXAMPLES=OFF",
            "-DUR_BUILD_TOOLS=OFF",
            "-DUR_ENABLE_SANITIZER=OFF",
            "-DUR_ENABLE_TRACING=OFF",
            f"-DFETCHCONTENT_BASE_DIR={self.work_root / f'd-{commit[:_COMMIT_PREFIX_LENGTH]}'}",
        ]
        for key, value in spec.adapter_definitions(install).items():
            argv.append(f"-D{key}={value}")
        if self._run(argv, None, env) != 0:
            self.console.warn(f"Configuring the {spec.vendor} adapter build failed.")
            return False
        return True

    def _build_target(self, spec: "GpuBackendSpec", build_dir: Path,
                      env: dict[str, str]) -> bool:
        """Build *spec*'s adapter target in the already-configured *build_dir*."""
        cmake = self.cfg.expand(self.cfg.cmake_exe) or "cmake"
        argv = [cmake, "--build", str(build_dir), "--target", spec.adapter_target]
        if self._run(argv, None, env) != 0:
            self.console.warn(f"Building the {spec.vendor} adapter target failed.")
            return False
        return True

    def _run(self, argv: list[str], cwd: Path | None, env: dict[str, str]) -> int:
        """Run *argv* through the injected runner, turning a missing executable into a failure."""
        try:
            return self.runner.run(argv, cwd, env)
        except FileNotFoundError as exc:
            self.console.warn(f"Command not found: {argv[0]} ({exc})")
            return 1

    def _stage_binaries(self, spec: "GpuBackendSpec",
                        build_dir: Path) -> list[Path] | None:
        """Copy the built adapter binaries into a staging directory, or return None."""
        staging = self.work_root / f"{spec.vendor}-stage"
        shutil.rmtree(staging, ignore_errors=True)
        staging.mkdir(parents=True)
        output_dir = build_dir / target_of(self.cfg).adapter_install_subdir
        staged: list[Path] = []
        for base_name in spec.adapter_binaries:
            for pattern in target_of(self.cfg).adapter_binary_patterns(base_name):
                matches = sorted(output_dir.glob(pattern))
                if not matches:
                    self.console.warn(
                        f"Expected {spec.vendor} adapter output {pattern} "
                        f"was not produced in {output_dir}.")
                    shutil.rmtree(staging, ignore_errors=True)
                    return None
                for match in matches:
                    destination = staging / match.name
                    shutil.copy2(match, destination)
                    staged.append(destination)
        return staged

    def _install_binaries(self, toolchain_root: Path, staged: list[Path]) -> bool:
        """Rename every staged binary into place, all or nothing.

        Any destination already present is first renamed aside, inside the
        staging directory, so it can be put back. Only once every existing
        destination has been moved aside does any staged file replace one;
        a failure at either stage rolls back everything already done, so
        *toolchain_root* ends up exactly as it started.
        """
        target_dir = toolchain_root / target_of(self.cfg).adapter_install_subdir
        target_dir.mkdir(parents=True, exist_ok=True)
        staging_dir = staged[0].parent

        previous: dict[Path, Path] = {}
        for source in staged:
            destination = target_dir / source.name
            if not destination.exists():
                continue
            previous_copy = staging_dir / (destination.name + ".previous")
            try:
                self.replace(destination, previous_copy)
            except OSError as exc:
                self.console.warn(
                    f"Could not move existing {destination} aside before install: {exc}")
                self._restore_previous(previous)
                return False
            previous[destination] = previous_copy

        installed: list[Path] = []
        for source in staged:
            destination = target_dir / source.name
            try:
                self.replace(source, destination)
            except OSError as exc:
                self.console.warn(f"Installing {destination} failed: {exc}")
                self._undo_installs(installed, previous)
                self._restore_previous(
                    {dest: prev for dest, prev in previous.items() if dest not in installed})
                return False
            installed.append(destination)

        for previous_copy in previous.values():
            try:
                self.unlink(previous_copy)
            except OSError as error:
                self.log.warning(
                    "%s was not deleted after the install (%s: %s); the file stays on disk",
                    previous_copy,
                    type(error).__name__,
                    error,
                )
        return True

    def _undo_installs(self, installed: list[Path], previous: dict[Path, Path]) -> None:
        """Undo every destination in *installed*: restore its previous file, or remove it."""
        for destination in installed:
            previous_copy = previous.get(destination)
            try:
                if previous_copy is not None:
                    self.replace(previous_copy, destination)
                else:
                    self.unlink(destination)
            except OSError as exc:
                state = f"restore from {previous_copy}" if previous_copy else "removal"
                self.console.warn(
                    f"Rollback failed: {destination} left in place, {state} failed: {exc}")

    def _restore_previous(self, previous: dict[Path, Path]) -> None:
        """Restore every destination moved aside in *previous* to its original path."""
        for destination, previous_copy in previous.items():
            try:
                self.replace(previous_copy, destination)
            except OSError as exc:
                self.console.warn(
                    f"Rollback failed: {previous_copy} could not be restored to "
                    f"{destination}: {exc}")
