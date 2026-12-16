# toolchain_identity.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Names the SYCL compiler a build uses, so a package built with another one is never reused."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any, Callable, Mapping, final

from sushicore.proc import K_TIMEOUT_EXIT_CODE, CommandRunner

from ...quiet_runner import quiet_runner
from ..toolchains.stamp import read_toolchain_stamp
from .package_error import PackageError

#: Prefix that distinguishes a platform C-ABI key from a compiler-specific C++ toolchain key.
K_C_ABI_PREFIX = "c-abi:"

#: Runs a command and returns its exit code and standard output.
Probe = Callable[[list[str]], tuple[int, str]]


def run_probe(command: list[str], runner: CommandRunner | None = None) -> tuple[int, str]:
    """Run *command*; return its exit code and its standard output.

    Args:
        command: The command words.
        runner: Runs the command, stopped after 30 seconds; the quiet runner when ``None``.

    Raises:
        PackageError: The command cannot start or times out.
    """
    try:
        code, output, error = (runner or quiet_runner()).capture(command, timeout=30)
    except OSError as exc:
        raise PackageError(f"cannot run {command[0]}: {exc}") from exc
    if code == K_TIMEOUT_EXIT_CODE:
        raise PackageError(f"cannot run {command[0]}: {error}")
    return code, output


#: Reads the toolchain stamp of an install folder; an install with none reads as empty.
ReadStamp = Callable[[Path], Mapping[str, Any]]


@final
class MemoryProbe:
    """Answers the exit code and the output set for a compiler, and runs nothing.

    Args:
        answers: The ``(exit code, standard output)`` to answer, by compiler path.

    Attributes:
        calls: Every command asked, in order.
    """

    def __init__(self, answers: Mapping[str, tuple[int, str]]) -> None:
        """Keep *answers*; no command has been asked yet."""
        self._answers = dict(answers)
        self.calls: list[list[str]] = []

    def __call__(self, command: list[str]) -> tuple[int, str]:
        """Record *command* and return the answer set for its executable.

        Raises:
            KeyError: No answer was set for ``command[0]``.
        """
        self.calls.append(list(command))
        return self._answers[command[0]]


@final
class MemoryIdentity:
    """Names every compiler with one identity and counts how often it was asked.

    Args:
        identity: What every compiler is named.

    Attributes:
        asked: The compiler path of every call, in order.
    """

    def __init__(self, identity: str = "tc") -> None:
        """Keep *identity*; nothing has been asked yet."""
        self._identity = identity
        self.asked: list[str] = []

    def __call__(self, compiler: str) -> str:
        """Record *compiler* and return the identity."""
        self.asked.append(compiler)
        return self._identity


def compiler_identity(compiler: str, probe: Probe = run_probe,
                      read_stamp: ReadStamp | None = None) -> str:
    """Return the identity of *compiler*: its ``--version`` hash, plus its toolchain tag.

    Args:
        read_stamp: Reads the stamp of an install folder; the toolchain stamp reader when None.

    Raises:
        PackageError: The compiler does not run, or prints nothing.
    """
    code, output = probe([compiler, "--version"])
    if code != 0 or not output.strip():
        raise PackageError(
            f"{compiler} --version gave no identity (exit {code}); a package key built on it "
            "would be a guess.")
    identity = hashlib.sha256(output.encode("utf-8")).hexdigest()[:16]
    reader = read_toolchain_stamp if read_stamp is None else read_stamp
    tag = str(reader(Path(compiler).resolve().parent.parent).get("tag") or "")
    return f"{identity}:{tag}" if tag else identity


def is_c_abi_identity(identity: str) -> bool:
    """Report whether *identity* names a platform C ABI rather than a specific C++ compiler."""
    return identity.startswith(K_C_ABI_PREFIX)


def c_abi_identity(compiler: str, probe: Probe = run_probe, *,
                   platform_name: str | None = None) -> str:
    """Return the platform C ABI identity of *compiler*, e.g. ``c-abi:windows-msvc``.

    On Windows, MSVC (``cl.exe``) and LLVM/Intel ``clang++`` targeting the MSVC ABI share
    ``c-abi:windows-msvc``, while MinGW/GNU compilers map to ``c-abi:windows-gnu``. On Linux
    and other POSIX systems, GCC and Clang share ``c-abi:linux-sysv``.
    """
    is_windows = (os.name == "nt") if platform_name is None else (platform_name == "windows")
    leaf = Path(compiler).name.lower()
    if is_windows and leaf in ("cl", "cl.exe"):
        return f"{K_C_ABI_PREFIX}windows-msvc"

    code, output = probe([compiler, "--version"])
    lower = output.lower()
    if code != 0 or not lower.strip():
        if is_windows and "msvc" in leaf:
            return f"{K_C_ABI_PREFIX}windows-msvc"
        raise PackageError(
            f"{compiler} --version gave no C ABI identity (exit {code}); a C-ABI package key "
            "built on it would be a guess.")

    if is_windows or "windows" in lower or "mingw" in lower:
        if "mingw" in lower or "windows-gnu" in lower or "msys" in lower:
            return f"{K_C_ABI_PREFIX}windows-gnu"
        return f"{K_C_ABI_PREFIX}windows-msvc"
    if "darwin" in lower or "apple" in lower:
        return f"{K_C_ABI_PREFIX}darwin-arm64" if "arm64" in lower else f"{K_C_ABI_PREFIX}darwin-sysv"
    return f"{K_C_ABI_PREFIX}linux-sysv"
