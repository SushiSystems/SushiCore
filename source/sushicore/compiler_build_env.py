# compiler_build_env.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The build environment of a module that needs a C++ compiler and no SYCL toolchain."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Callable, Mapping, final

from .build_env import merge_env, prepend_path, read_cache, snapshot_windows, write_cache
from .message_console import MessageConsole
from .proc import CommandRunner
from .stack_build_config import StackBuildConfig

#: The prefixes whose programs and libraries a Linux system finds by itself.
K_SYSTEM_PREFIXES = frozenset({"/", "/usr", "/usr/local"})


@final
class CompilerBuildEnv:
    """Composes the environment the module's cmake, ctest and programs run under.

    Args:
        console: The CLI's console module.
        cache_name: Filename of the Visual Studio snapshot, inside the build folder.
        runner: Runs the script of Visual Studio; a quiet one of its own when None.
    """

    __slots__ = ("_console", "_cache_name", "_runner")

    def __init__(self, *, console: MessageConsole, cache_name: str,
                 runner: CommandRunner | None = None) -> None:
        self._console = console
        self._cache_name = cache_name
        self._runner = runner

    def load(self, cfg: StackBuildConfig, compiler: str, build_dir: Path,
             environment: Mapping[str, str]) -> dict[str, str]:
        """Return a copy of *environment* with what *compiler* needs; an empty one needs nothing.

        That is the Visual Studio snapshot on Windows, cached in *build_dir*, and what
        `add_compiler_folders` adds.
        """
        if not compiler:
            return dict(environment)
        build_dir.mkdir(parents=True, exist_ok=True)
        snapshot = self._snapshot(cfg, build_dir / self._cache_name) if cfg.is_windows else None
        env = merge_env(environment, snapshot) if snapshot else dict(environment)
        add_compiler_folders(env, compiler, windows=cfg.is_windows)
        return env

    def _snapshot(self, cfg: StackBuildConfig, cache_file: Path) -> dict[str, str] | None:
        """Return the Visual Studio environment, from *cache_file* when its script is the same."""
        key = hashlib.sha256(json.dumps([cfg.platform, cfg.vs_vcvars]).encode()).hexdigest()
        cached = read_cache(cache_file, key)
        if cached is not None:
            return cached
        snapshot = snapshot_windows(cfg, self._console, self._runner)
        if snapshot:
            write_cache(cache_file, key, snapshot)
        return snapshot


def add_compiler_folders(env: dict[str, str], compiler: str, *, windows: bool,
                         which: Callable[..., str | None] = shutil.which) -> None:
    """Put the folder of *compiler* first on PATH unless PATH finds it, and add its libraries on Linux.

    A bare name, and a compiler of the system, add nothing. The system's lies beside other programs
    of its age: `/usr/bin` put first took an older cmake than the one PATH names.
    """
    if not Path(compiler).is_absolute():
        return
    path = next((value for name, value in env.items() if name.upper() == "PATH"), "")
    program = Path(which(compiler, path=path) or compiler)
    if program.parent.parent.as_posix() in K_SYSTEM_PREFIXES:
        return
    found = which(program.name, path=path)
    if not found or Path(found).resolve() != program.resolve():
        prepend_path(env, "PATH", [str(program.parent)])
    libraries = program.parent.parent / "lib"
    if not windows and libraries.is_dir():
        prepend_path(env, "LD_LIBRARY_PATH", [str(libraries)])
