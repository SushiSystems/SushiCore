# build_env.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Snapshots the environment a build runs under and caches it on disk.

The reasoning is in the overview document in the version history, section `build_env`.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
from pathlib import Path
from typing import Callable, Mapping, Sequence, final

from .errors import ProjectRootNotFoundError
from .message_console import MessageConsole
from .proc import CommandRunner
from .profile import ModuleProfile
from .provision.gpu.registry import DEFAULT_REGISTRY, Registry
from .provision.gpu.toolkit_environment import ToolkitEnvironment
from .provision.processor_driver import (
    K_DRIVER_STAMP, K_LAYOUTS, K_PROCESSOR_DRIVER, driver_in)
from .provision.toolchains.sycl_toolchain import EnvironmentScript
from .quiet_runner import quiet_runner
from .stack_build_config import StackBuildConfig

_log = logging.getLogger(__name__)


def merge_env(base: Mapping[str, str], overlay: Mapping[str, str]) -> dict[str, str]:
    """Merge *overlay* into *base*, prepending PATH into the base's case variant.

    PATH is collapsed into the *single* case variant the base already uses (for
    instance Windows' "Path"). Writing the overlay's "PATH" as a new key while
    base keeps "Path" leaves two conflicting entries; Windows then honours only
    one of them for child processes, so toolchain directories added to the other
    silently vanish from DLL and executable resolution.
    """
    merged = dict(base)
    path_key = next((k for k in merged if k.upper() == "PATH"), None)
    for k, v in overlay.items():
        if k.upper() == "PATH":
            target = path_key or k
            existing = merged.get(target, "")
            merged[target] = v + os.pathsep + existing if existing else v
            path_key = target
        else:
            merged[k] = v
    return merged


def prepend_path(env: dict[str, str], var: str, dirs: Sequence[str]) -> None:
    """Prepend *dirs* to the (case-insensitive) *var* path entry of *env*."""
    if not dirs:
        return
    key = next((k for k in env if k.upper() == var.upper()), var)
    existing = env.get(key, "")
    env[key] = os.pathsep.join(list(dirs) + ([existing] if existing else []))


def append_path(env: dict[str, str], var: str, dirs: Sequence[str]) -> None:
    """Append *dirs* to the (case-insensitive) *var* path entry of *env*, behind what it holds."""
    if not dirs:
        return
    key = next((k for k in env if k.upper() == var.upper()), var)
    existing = env.get(key, "")
    env[key] = os.pathsep.join(([existing] if existing else []) + list(dirs))


#: Run-time accelerator choices no snapshot may carry; see the overview document in the version history.
RUNTIME_DEVICE_VARS = frozenset({
    "ONEAPI_DEVICE_SELECTOR",
    "SYCL_DEVICE_FILTER",
    "SYCL_DEVICE_ALLOWLIST",
    "SY_DEVICE_FILTER",
    "CUDA_VISIBLE_DEVICES",
    "HIP_VISIBLE_DEVICES",
    "ZE_AFFINITY_MASK",
})


def without_device_selection(env: Mapping[str, str]) -> dict[str, str]:
    """Copy *env* without the variables that choose an accelerator.

    Applied to a snapshot before it is cached and to one read back, so a cache
    written before this existed heals on its next read rather than having to be
    deleted by hand.
    """
    return {k: v for k, v in env.items() if k.upper() not in RUNTIME_DEVICE_VARS}


#: The scratch folder a process writes into; the caller's, never a snapshot's.
CALLER_TEMP_VARS = frozenset({"TMP", "TEMP"})


def without_caller_choices(env: Mapping[str, str]) -> dict[str, str]:
    """Copy *env* without the device selection and the scratch folder, both the caller's choice."""
    return {k: v for k, v in without_device_selection(env).items()
            if k.upper() not in CALLER_TEMP_VARS}


def set_by_script(produced: Mapping[str, str], caller: Mapping[str, str]) -> dict[str, str]:
    """Return what a script changed: the entries of *produced* that *caller* holds otherwise.

    A variable the script left alone stays the caller's, so a later run sees its new value.
    """
    return without_caller_choices({name: value for name, value in produced.items()
                                   if caller.get(name) != value})


def parse_windows_set(output: str) -> dict[str, str]:
    """Parse the KEY=VALUE lines that cmd.exe's ``set`` prints."""
    env: dict[str, str] = {}
    for line in output.splitlines():
        key, sep, value = line.partition("=")
        if sep and key:
            env[key] = value
    return env


def snapshot_windows(cfg: StackBuildConfig, console: MessageConsole,
                     runner: CommandRunner | None = None) -> dict[str, str] | None:
    """Run vcvars64 in a child shell and return the environment it produced.

    None when no vcvars is configured or it fails, which callers treat as "use
    the current environment" rather than an error: a machine with MSVC already
    on PATH needs no snapshot.
    """
    vcvars = cfg.expand(cfg.vs_vcvars)
    if not (vcvars and Path(vcvars).is_file()):
        return None
    return _snapshot(vcvars, console, runner, redirect="",
                     loading="Loading Visual Studio environment (vcvars64)...",
                     failed="vcvars64 returned non-zero; using current env.")


def snapshot_vcvars(vcvars: Path, console: MessageConsole,
                    runner: CommandRunner | None = None) -> dict[str, str] | None:
    """Run *vcvars* in a child shell and return the environment it produced, or None."""
    return _snapshot(str(vcvars), console, runner, redirect=" >nul",
                     loading=f"Loading Visual Studio environment from {vcvars}",
                     failed="vcvars64.bat returned non-zero; using the current env.")


def _snapshot(vcvars: str, console: MessageConsole, runner: CommandRunner | None, *,
              redirect: str, loading: str, failed: str) -> dict[str, str] | None:
    """Run `call "<vcvars>"<redirect> && set` in cmd and return the parsed environment, or None."""
    console.info(loading)
    # One string, not a list, keeps the quotes around the vcvars path intact.
    script = 'cmd /c call "' + vcvars + '"' + redirect + ' && set'
    code, stdout, _ = (runner if runner is not None else quiet_runner()).capture(script)
    if code != 0:
        console.warn(failed)
        return None
    return set_by_script(parse_windows_set(stdout), os.environ)


def snapshot_script(script: EnvironmentScript | None, console: MessageConsole,
                    runner: CommandRunner | None = None) -> dict[str, str] | None:
    """Source *script* in bash and return the environment it produced, or None.

    None when there is no script or it fails, which callers treat as "use the current
    environment".
    """
    if script is None or not script.path.is_file():
        return None
    console.info(f"Loading the environment of {script.path}...")
    # env -0 separates the pairs with NUL, so a value of several lines survives.
    command = " ".join(("source", f'"{script.path}"', *script.arguments, ">/dev/null 2>&1; env -0"))
    code, stdout, _ = (runner if runner is not None else quiet_runner()).capture(
        ["bash", "-c", command])
    if code != 0:
        console.warn(f"{script.path.name} returned non-zero; using current env.")
        return None
    pairs = (chunk.partition("=") for chunk in stdout.split("\0") if "=" in chunk)
    return set_by_script({key: value for key, _, value in pairs}, os.environ)


#: The format of a cached snapshot: 2 holds what a script changed, the one before it everything.
K_CACHE_FORMAT = 2


def read_cache(cache_file: Path, key: str) -> dict[str, str] | None:
    """The cached snapshot when it was produced by *key* in today's format, else None."""
    if not cache_file.is_file():
        return None
    try:
        cached = json.loads(cache_file.read_text())
    except (json.JSONDecodeError, OSError):
        return None
    if (not isinstance(cached, dict) or cached.get("format_version") != K_CACHE_FORMAT
            or cached.get("key") != key):
        return None
    env = cached.get("env")
    return without_caller_choices(env) if isinstance(env, dict) else None


def write_cache(cache_file: Path, key: str, env: Mapping[str, str]) -> None:
    """Store *env* under *key*. Failing to write is not failing to build."""
    try:
        cache_file.write_text(json.dumps(
            {"format_version": K_CACHE_FORMAT, "key": key, "env": dict(env)}))
    except OSError as error:
        _log.warning(
            "the environment snapshot was not cached at %s (%s: %s); the next build takes it again",
            cache_file,
            type(error).__name__,
            error,
        )


@final
class StackBuildEnv:
    """The build environment for a module that consumes the shared toolchain.

    Args:
        profile: Supplies the siblings that belong in the cache key.
        console: The CLI's console module.
        find_root: The CLI's project-root resolver.
        cache_name: Filename of the on-disk snapshot, inside the build dir.
        gpu_backends: The GPU backends whose toolkits a build and a program find.
    """

    __slots__ = ("_profile", "_console", "_find_root", "_cache_name", "_gpu_backends")

    def __init__(self, *, profile: ModuleProfile, console: MessageConsole,
                 find_root: Callable[[], Path], cache_name: str = ".sushi_env.json",
                 gpu_backends: Registry = DEFAULT_REGISTRY) -> None:
        self._profile = profile
        self._console = console
        self._find_root = find_root
        self._cache_name = cache_name
        self._gpu_backends = gpu_backends

    def cache_key(self, cfg: StackBuildConfig) -> str:
        """Hash of everything that would change the snapshot.

        The toolchain's script is in here because a setting can name another one of the same
        toolchain. The sibling directories are in here because moving one changes which
        toolchain bundle gets injected. They come from the profile rather than
        being listed again, which is exactly where the three copies differed.
        """
        material: dict[str, str] = {"platform": cfg.platform, "vs_vcvars": cfg.vs_vcvars,
                                    "toolchain": cfg.sycl_toolchain().name}
        script = None if cfg.is_windows else self._toolchain_script(cfg)
        if script is not None:
            material["script"] = str(script.path)
        for name in self._profile.siblings:
            material[name + "_dir"] = str(getattr(cfg, name + "_dir", ""))
        return hashlib.sha256(
            json.dumps(material, sort_keys=True).encode()
        ).hexdigest()

    def inject_toolchain(self, cfg: StackBuildConfig, env: dict[str, str],
                         build_dir: Path | None = None) -> None:
        """Add the folders the chosen toolchain names, and vcpkg's, to a build or run environment.

        Neither platform ships a system SYCL compiler, so the toolchain's programs must be on
        PATH, and on Linux its libraries on LD_LIBRARY_PATH, for the compiler and its SYCL
        runtime libraries to resolve at build and run time. A toolchain no setting and no install
        names is the one *build_dir* was configured with.
        """
        try:
            root = self._find_root()
        except ProjectRootNotFoundError:
            return
        search = cfg.toolchain_search(root)
        folders = cfg.sycl_toolchain().search_folders(
            search if build_dir is None else search.of_tree(build_dir))
        prepend_path(env, "PATH", [name for name in folders.programs if Path(name).is_dir()])
        if not cfg.is_windows:
            prepend_path(env, "LD_LIBRARY_PATH",
                         [name for name in folders.libraries if Path(name).is_dir()])

        # The runtime DLL needs vcpkg's bin on PATH on Windows; see the overview document in the version history.
        if cfg.is_windows:
            vcpkg = cfg.resolved_vcpkg(root)
            if vcpkg:
                vcpkg_bin = Path(vcpkg) / "installed" / cfg.vcpkg_triplet / "bin"
                if vcpkg_bin.is_dir():
                    prepend_path(env, "PATH", [str(vcpkg_bin)])

    def inject_gpu_toolkits(self, cfg: StackBuildConfig, env: dict[str, str]) -> None:
        """Add what each GPU toolkit of this machine states, behind what *env* already holds.

        A program then finds the runtime its GPU adapter loads, and a configure the toolkit's
        root, without a flag. A machine without the toolkit gets nothing.
        """
        for spec in self._gpu_backends.all():
            install = spec.locator.locate(cfg) if spec.environment is not None else None
            if install is None:
                continue
            self._state_toolkit(cfg, env, spec.environment(install))

    def inject_processor_driver(self, cfg: StackBuildConfig, env: dict[str, str]) -> None:
        """Point the OpenCL loader of a program at the processor's driver ``setup`` fetched.

        A machine whose own driver runs on the processor has none fetched and gets nothing.
        """
        layout = K_LAYOUTS.get(cfg.platform)
        try:
            root = self._find_root()
        except ProjectRootNotFoundError:
            return
        folder = cfg.toolchain_search(root).installed((K_PROCESSOR_DRIVER,), K_DRIVER_STAMP)
        driver = driver_in(folder, layout) if folder is not None and layout is not None else None
        if driver is not None and layout is not None:
            self._state_toolkit(cfg, env, layout.environment(driver))

    @staticmethod
    def _state_toolkit(cfg: StackBuildConfig, env: dict[str, str],
                       stated: ToolkitEnvironment) -> None:
        """Add the variables *env* lacks and the folders of *stated*, behind what *env* holds."""
        for name, value in stated.variables.items():
            env.setdefault(name, value)
        folders = {"PATH": stated.folders.programs}
        if not cfg.is_windows:
            folders["LD_LIBRARY_PATH"] = stated.folders.libraries
        for name, held in folders.items():
            append_path(env, name, [folder for folder in held if Path(folder).is_dir()])

    def _complete(self, cfg: StackBuildConfig, env: dict[str, str],
                  build_dir: Path) -> dict[str, str]:
        """Return *env* with the toolchain, the GPU toolkits and the processor's driver added."""
        self.inject_toolchain(cfg, env, build_dir)
        self.inject_gpu_toolkits(cfg, env)
        self.inject_processor_driver(cfg, env)
        return env

    def _toolchain_script(self, cfg: StackBuildConfig) -> EnvironmentScript | None:
        """Return the script a Linux build sources for the chosen toolchain, or None."""
        try:
            root = self._find_root()
        except ProjectRootNotFoundError:
            return None
        return cfg.sycl_toolchain().environment_script(cfg.toolchain_search(root))

    def load(self, cfg: StackBuildConfig, build_dir: Path) -> dict[str, str]:
        """Return the environment for build, test and run subprocesses.

        Falls back to the current ``os.environ`` when no toolchain script is
        configured: a machine with clang++ and MSVC already on PATH needs no
        snapshot, and that is not an error.
        """
        build_dir.mkdir(parents=True, exist_ok=True)
        cache_file = build_dir / self._cache_name
        key = self.cache_key(cfg)

        cached = read_cache(cache_file, key)
        if cached is not None:
            return self._complete(cfg, merge_env(os.environ, cached), build_dir)

        snapshot = (snapshot_windows(cfg, self._console) if cfg.is_windows
                    else snapshot_script(self._toolchain_script(cfg), self._console))
        if not snapshot:
            return self._complete(cfg, dict(os.environ), build_dir)

        write_cache(cache_file, key, snapshot)
        return self._complete(cfg, merge_env(os.environ, snapshot), build_dir)
