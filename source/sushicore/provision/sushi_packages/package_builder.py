# package_builder.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Builds and installs one Sushi library through the library's own CLI."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Mapping, Protocol, Sequence, final

from sushicore.proc import CommandRunner

from ...quiet_runner import quiet_runner
from .build_tree import BuildTree
from .compiler_check import CompilerCheck
from .library_cli import ILibraryCliFinder, LibraryCli
from .package_environment import PackageEnvironment
from .package_error import PackageError
from .package_key import PackageKey
from .toolchain_choice import ToolchainChoice

#: The folder of the library's builds; a package tree lives below it.
K_BUILD_FOLDER = "build"


class Run(Protocol):
    """Runs a command in a folder with an environment and returns its exit code."""

    def __call__(self, command: list[str], cwd: Path, env: Mapping[str, str]) -> int:
        """Run *command*; return its exit code."""


def run_process(command: list[str], cwd: Path, env: Mapping[str, str],
                runner: CommandRunner | None = None) -> int:
    """Run *command* in *cwd* with *env*; return its exit code.

    Args:
        runner: Runs the command; the quiet runner when ``None``.

    Raises:
        PackageError: The command cannot start.
    """
    try:
        return (runner or quiet_runner()).run(command, cwd, dict(env))
    except OSError as exc:
        raise PackageError(f"cannot run {command[0]}: {exc}") from exc


@final
class MemoryRun:
    """Runs nothing: it records each command and answers an exit code per call.

    Args:
        codes: The exit codes to answer, in call order.
        effects: What the command at the same position leaves behind, such as a cache file.

    Attributes:
        calls: The ``(command, cwd, env)`` of every call, in order.
    """

    def __init__(self, codes: Sequence[int] = (0, 0),
                 effects: Sequence[Callable[[], None]] = ()) -> None:
        """Keep the exit *codes* and the *effects*; no command has run yet."""
        self._codes = list(codes)
        self._effects = list(effects)
        self.calls: list[tuple[list[str], Path, dict[str, str]]] = []

    def __call__(self, command: list[str], cwd: Path, env: Mapping[str, str]) -> int:
        """Record the call, run its effect when it has one, and answer the next code."""
        position = len(self.calls)
        self.calls.append((list(command), cwd, dict(env)))
        if position < len(self._effects):
            self._effects[position]()
        return self._codes[position]


@final
@dataclass(frozen=True, slots=True)
class BuildRequest:
    """What one library build needs."""

    key: PackageKey
    checkout: Path
    #: The library's CLI command, such as ``sr``.
    cli: str
    #: Where the install goes: the staged prefix.
    prefix: Path
    #: The compiler the consumer builds with.
    compiler: str
    #: The install prefix of each package already chosen below the library, by name.
    below: Mapping[str, Path] = field(default_factory=dict)
    #: When True, omit SUSHISTACK_CXX so the library CLI builds with its own toolchain.
    own_toolchain: bool = False
    #: The SYCL toolchain of the whole build, handed to the library's CLI.
    toolchain: ToolchainChoice | None = None


class IPackageBuilder(Protocol):
    """Builds the package a request names into the request's prefix."""

    def build(self, request: BuildRequest) -> None:
        """Build and install; raise :class:`PackageError` on failure."""


@final
class RecordingBuilder:
    """Builds nothing: it records each request in ``requests`` and installs the files an install leaves.

    Args:
        spellings: The CMake spelling of each library's package; the name when absent.
        fail: Whether every build raises.
        pass_time: Called with the seconds a build takes, so a test clock moves.
    """

    def __init__(self, spellings: Mapping[str, str] | None = None, fail: bool = False,
                 pass_time: Callable[[float], None] = lambda _seconds: None,
                 build_seconds: float = 0.0) -> None:
        """Keep the settings; nothing has been built yet."""
        self._spellings = dict(spellings or {})
        self._fail = fail
        self._pass_time = pass_time
        self._seconds = build_seconds
        self.requests: list[BuildRequest] = []

    def build(self, request: BuildRequest) -> None:
        """Record *request*, then fill its prefix with a config file and a ``bin`` folder.

        Raises:
            PackageError: The builder was made to fail.
        """
        self.requests.append(request)
        if self._fail:
            raise PackageError("the build failed")
        spelling = self._spellings.get(request.key.name, request.key.name)
        config = request.prefix / "lib" / "cmake" / spelling
        config.mkdir(parents=True)
        (config / f"{spelling}Config.cmake").write_text("", encoding="utf-8")
        (request.prefix / "bin").mkdir()
        self._pass_time(self._seconds)


@final
class CliPackageBuilder:
    """Runs ``<cli> build`` then ``<cli> package`` in the library's checkout."""

    def __init__(self, run: Run, check: CompilerCheck, environment: PackageEnvironment,
                 finder: ILibraryCliFinder) -> None:
        """Bind the builder to what touches the machine.

        Args:
            run: Runs a command.
            check: Compares the compiler of the build tree with the key's.
            environment: Assembles the environment of the build.
            finder: Finds the library's CLI.
        """
        self._run = run
        self._check = check
        self._environment = environment
        self._finder = finder

    def build(self, request: BuildRequest) -> None:
        """Check the tree, build, check the tree again, then install.

        Raises:
            PackageError: The library has no such CLI, a command fails, or the build tree was made
                with another compiler.
        """
        key = request.key
        tree = BuildTree(key.build_type, key.options, key.toolchain, key.sycl)
        relative = f"{K_BUILD_FOLDER}/{tree.folder}"
        folder = request.checkout / K_BUILD_FOLDER / tree.folder
        cli = self._finder.find(request.checkout, request.cli)
        env = self._environment.assemble(request.compiler, request.below, cli.source,
                                         pass_compiler=not request.own_toolchain,
                                         toolchain=request.toolchain, gpus=key.gpus)
        self._check.verify(folder, key.toolchain)
        self._step(cli, ["build", "--type", key.build_type, "--build-dir", relative, "--lean",
                         *key.options], request, env)
        self._check.verify(folder, key.toolchain)
        self._step(cli, ["package", "--build-dir", relative, "--prefix", str(request.prefix),
                         "--no-archive", "--force"], request, env)

    def _step(self, cli: LibraryCli, arguments: list[str], request: BuildRequest,
              env: Mapping[str, str]) -> None:
        """Run *cli* once with *arguments*; raise when it exits non-zero."""
        code = self._run([*cli.command, *arguments], request.checkout, env)
        if code != 0:
            raise PackageError(f"`{' '.join([cli.name, *arguments])}` failed with exit {code} "
                               f"in {request.checkout}.")
