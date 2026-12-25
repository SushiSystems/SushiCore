# proc.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The one brick that spawns child processes on behalf of a CLI.

Every operation hands a child's output to the console line by line, so in machine mode
it is an event and never a line on stdout.
"""

from __future__ import annotations

import locale
import os
import shlex
import shutil
import subprocess
from pathlib import Path
from typing import IO, Any, Mapping, Protocol, final

K_TIMEOUT_EXIT_CODE = 124
"""The exit code a capture returns when its command outlives its timeout, as GNU `timeout` returns."""

K_DRAIN_SECONDS = 2.0
"""How long the output of a command that was ended is read for, when a process that got away holds its pipe."""

K_QUIET_TAIL_LINES = 20
"""How many of the last output lines a quiet run shows when its command fails."""


class RichConsoleLike(Protocol):
    """The one Rich console method this needs, so `console` is not typed `object`."""

    def print(self, *objects: object, **kwargs: object) -> None:
        """Prints *objects* the way Rich does."""


class ConsoleLike(Protocol):
    """The slice of a CLI's console module this needs."""

    console: RichConsoleLike

    def command(self, text: str) -> None:
        """Prints a command line."""

    def info(self, text: str) -> None:
        """Prints an info line."""

    def error(self, text: str) -> None:
        """Prints an error line."""

    def warn(self, text: str) -> None:
        """Prints a warning line."""

    def is_machine(self) -> bool:
        """Reports whether output is machine-readable JSON."""


def emit_output_line(console: ConsoleLike, line: str) -> None:
    """Hand one line of a child's output to *console*.

    In machine mode the line is an `info` event. Otherwise it is printed with markup off,
    because child output carries literal "[file:line]" and "[[nodiscard]]" tags that Rich
    would parse as console markup and silently drop.
    """
    if console.is_machine():
        console.info(line)
        return
    console.console.print(line, markup=False, highlight=False, soft_wrap=True)


class CommandRunner(Protocol):
    """The surface callers use to run external commands: path lookup, run, run drained and capture."""

    def resolve_exe(self, name: str, env: Mapping[str, str] | None = None) -> str:
        """Return the executable *name* resolved against *env*'s PATH, or *name* itself."""
        ...

    def run(self, cmd: list[str], cwd: Path | None, env: dict[str, str] | None = None,
            *, timeout: float | None = None, stdin: IO[str] | None = None) -> int:
        """Run *cmd* in *cwd* and return its exit code; in machine mode its output is re-emitted.

        A command still running after *timeout* seconds is stopped, with every process it
        started, and the run returns `K_TIMEOUT_EXIT_CODE`. The command reads *stdin*, an open
        file, when it is given and this process's own input when it is not.
        """
        ...

    def run_drained(self, cmd: list[str], cwd: Path | None, env: dict[str, str] | None = None,
                    *, dry_run: bool = False, check: bool = False) -> int:
        """Run *cmd*, re-emit its output line by line and return its exit code.

        A dry run echoes the command, starts nothing and returns 0. With *check*, a non-zero
        exit code is also reported as one error.
        """
        ...

    def run_quiet(self, cmd: list[str], cwd: Path | None = None,
                  env: dict[str, str] | None = None, *, dry_run: bool = False) -> bool:
        """Run *cmd* showing no output unless it fails, and return whether it exited 0.

        A failed run shows the last `K_QUIET_TAIL_LINES` lines of its output. A dry run echoes
        the command, starts nothing and returns True.
        """
        ...

    def capture(self, cmd: list[str] | str, cwd: Path | None = None,
                env: dict[str, str] | None = None, timeout: float | None = None,
                *, input_text: str | None = None,
                encoding: str | None = None) -> tuple[int, str, str]:
        """Run *cmd* quietly and return its exit code, stdout and stderr.

        A string *cmd* reaches the operating system as one command line, so quotes inside it
        survive. *input_text* is written to the command's stdin, and *encoding* decodes its
        output; None means the locale's. A command still running after *timeout* seconds is
        stopped, and the capture returns `K_TIMEOUT_EXIT_CODE` with a stderr that says it
        timed out.
        """
        ...

    def capture_bytes(self, cmd: list[str], cwd: Path | None = None,
                      env: dict[str, str] | None = None,
                      timeout: float | None = None) -> tuple[int, bytes, bytes]:
        """Run *cmd* quietly and return its exit code, stdout and stderr as undecoded bytes."""
        ...


@final
class Runner:
    """Runs external commands and says what it ran; implements :class:`CommandRunner`.

    @param console A CLI's console module.
    @param program The CLI's command name ("sr", "se", ...), used in guidance.
    @param missing_exit_code Code `run` and `run_drained` return for a missing executable.
    @param catch_interrupt Whether `run` and `run_drained` turn Ctrl+C into a warning and 130.
    """

    __slots__ = ("_console", "_program", "_missing_exit_code", "_catch_interrupt")

    def __init__(self, console: ConsoleLike, program: str, *,
                 missing_exit_code: int = 1, catch_interrupt: bool = False) -> None:
        self._console = console
        self._program = program
        self._missing_exit_code = missing_exit_code
        self._catch_interrupt = catch_interrupt

    def resolve_exe(self, name: str, env: Mapping[str, str] | None = None) -> str:
        """The full path to *name* from *env*'s PATH, or *name* itself.

        A full path stops subprocess.CreateProcess from doing its own PATH lookup against a
        plain-dict env. Every PATH-spelled key is searched, joined in the env's iteration order,
        because a Windows env can hold both "Path" and "PATH" and a single-key read would miss a
        tool on the other.
        """
        if env is None:
            return shutil.which(name) or name
        paths = [v for k, v in env.items() if k.upper() == "PATH" and v]
        env_path = os.pathsep.join(paths) if paths else None
        return shutil.which(name, path=env_path) or shutil.which(name) or name

    def _not_found(self, name: str) -> None:
        self._console.error(
            f"Executable not found: '{name}'.\n"
            f"  - it is not on PATH and no explicit path is configured.\n"
            f"  - set its path in config.local.toml "
            f"(e.g. cmake_exe / ctest_exe / ninja_exe), or\n"
            f"  - run `{self._program} config` to see what the CLI resolved.")

    def _begin(self, cmd: list[str], env: Mapping[str, str] | None,
               dry_run: bool) -> list[str] | None:
        """Echo *cmd* and return it with its executable resolved, or None on a dry run."""
        resolved = list(cmd)
        resolved[0] = self.resolve_exe(cmd[0], env)
        self._console.command(subprocess.list2cmdline(resolved))
        if dry_run:
            self._console.info("(dry-run) not executed")
            return None
        return resolved

    def _interrupted(self) -> int:
        """Warn that the child was interrupted and return 130."""
        self._console.warn("Interrupted.")
        return 130

    def run(self, cmd: list[str], cwd: Path | None, env: dict[str, str] | None = None,
            *, timeout: float | None = None, stdin: IO[str] | None = None) -> int:
        """Run *cmd*, letting the child inherit this process's stdout.

        In machine mode the child must not reach stdout, so its output is drained and
        re-emitted. A command still running after *timeout* seconds is stopped and the run
        returns `K_TIMEOUT_EXIT_CODE`. The child reads *stdin*, an open file, when it is given.
        """
        if timeout is not None:
            return self._run_timed(cmd, cwd, env, timeout, stdin)
        if self._console.is_machine():
            return self._drained(cmd, cwd, env, dry_run=False, check=False, stdin=stdin)
        resolved = list(cmd)
        resolved[0] = self.resolve_exe(cmd[0], env)
        self._console.command(subprocess.list2cmdline(resolved))
        try:
            extra = {} if stdin is None else {"stdin": stdin}
            return subprocess.run(resolved, cwd=_cwd_text(cwd), env=env, **extra).returncode
        except FileNotFoundError:
            self._not_found(cmd[0])
            return self._missing_exit_code
        except KeyboardInterrupt:
            if not self._catch_interrupt:
                raise
            return self._interrupted()

    def _run_timed(self, cmd: list[str], cwd: Path | None, env: dict[str, str] | None,
                   timeout: float, stdin: IO[str] | None) -> int:
        """Run *cmd* under *timeout*; in machine mode its output is piped and re-emitted."""
        resolved = list(cmd)
        resolved[0] = self.resolve_exe(cmd[0], env)
        self._console.command(subprocess.list2cmdline(resolved))
        machine = self._console.is_machine()
        try:
            piped = dict(stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         encoding="utf-8", errors="replace") if machine else {}
            done = _finish(resolved, cwd, env, timeout, stdin=stdin, **piped)
            for line in (done.stdout or "").splitlines():
                emit_output_line(self._console, line)
            return done.returncode
        except subprocess.TimeoutExpired:
            return K_TIMEOUT_EXIT_CODE
        except FileNotFoundError:
            self._not_found(cmd[0])
            return self._missing_exit_code
        except KeyboardInterrupt:
            if not self._catch_interrupt:
                raise
            return self._interrupted()

    def run_drained(self, cmd: list[str], cwd: Path | None, env: dict[str, str] | None = None,
                    *, dry_run: bool = False, check: bool = False) -> int:
        """Run *cmd* with its output piped here and re-emitted line by line.

        Draining the pipe ourselves is what keeps ctest's gtest_discover_tests
        step reliable on Windows: when ctest's stdout is an inherited, slowly
        drained pipe, the discovery child intermittently stalls and registers
        nothing, surfacing as "No tests were found".
        """
        return self._drained(cmd, cwd, env, dry_run=dry_run, check=check, stdin=None)

    def _drained(self, cmd: list[str], cwd: Path | None, env: dict[str, str] | None,
                 *, dry_run: bool, check: bool, stdin: IO[str] | None) -> int:
        """Run *cmd* as `run_drained` does, its child reading *stdin* when it is given."""
        resolved = self._begin(cmd, env, dry_run)
        if resolved is None:
            return 0
        try:
            process = subprocess.Popen(
                resolved, cwd=_cwd_text(cwd), env=env, stdin=stdin,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace", bufsize=1)
        except FileNotFoundError:
            self._not_found(cmd[0])
            return self._missing_exit_code
        try:
            if process.stdout is not None:
                for line in process.stdout:
                    emit_output_line(self._console, line.rstrip("\n"))
            code = process.wait()
        except KeyboardInterrupt:
            if not self._catch_interrupt:
                raise
            process.terminate()
            process.wait()
            return self._interrupted()
        if check and code != 0:
            self._console.error(f"Command failed ({code}).")
        return code

    def run_quiet(self, cmd: list[str], cwd: Path | None = None,
                  env: dict[str, str] | None = None, *, dry_run: bool = False) -> bool:
        """Run *cmd* showing no output unless it fails, and return whether it exited 0.

        A missing executable is reported as one error and counts as a failure.
        """
        resolved = self._begin(cmd, env, dry_run)
        if resolved is None:
            return True
        try:
            done = subprocess.run(
                resolved, cwd=_cwd_text(cwd), env=env,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace")
        except FileNotFoundError:
            self._not_found(cmd[0])
            return False
        except KeyboardInterrupt:
            if not self._catch_interrupt:
                raise
            self._interrupted()
            return False
        if done.returncode != 0:
            for line in (done.stdout or "").splitlines()[-K_QUIET_TAIL_LINES:]:
                emit_output_line(self._console, line)
        return done.returncode == 0

    def capture(self, cmd: list[str] | str, cwd: Path | None = None,
                env: dict[str, str] | None = None, timeout: float | None = None,
                *, input_text: str | None = None,
                encoding: str | None = None) -> tuple[int, str, str]:
        """Run *cmd* quietly and return its exit code, stdout and stderr.

        A string *cmd* reaches the operating system as one command line. A command still
        running after *timeout* seconds is stopped, and the capture returns
        `K_TIMEOUT_EXIT_CODE`, the output read until then, and a stderr that says it timed out.
        """
        program = _program_of(cmd)
        try:
            result = _finish(
                self._resolved(cmd, env), cwd, env, timeout, input_text=input_text,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding=encoding,
                errors="replace")
        except subprocess.TimeoutExpired as expired:
            stdout = expired.stdout if isinstance(expired.stdout, str) else ""
            return K_TIMEOUT_EXIT_CODE, stdout, timed_out_message(program, timeout)
        except FileNotFoundError:
            return self._missing_exit_code, "", not_found_message(program)
        except KeyboardInterrupt:
            if not self._catch_interrupt:
                raise
            return self._interrupted(), "", ""
        return result.returncode, result.stdout, result.stderr

    def capture_bytes(self, cmd: list[str], cwd: Path | None = None,
                      env: dict[str, str] | None = None,
                      timeout: float | None = None) -> tuple[int, bytes, bytes]:
        """Run *cmd* quietly and return its exit code, stdout and stderr as undecoded bytes.

        A timeout and a missing executable answer as `capture` does, with their message as bytes.
        """
        try:
            result = _finish(self._resolved(cmd, env), cwd, env, timeout,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except subprocess.TimeoutExpired as expired:
            stdout = expired.stdout if isinstance(expired.stdout, bytes) else b""
            return K_TIMEOUT_EXIT_CODE, stdout, timed_out_message(cmd[0], timeout).encode()
        except FileNotFoundError:
            return self._missing_exit_code, b"", not_found_message(cmd[0]).encode()
        except KeyboardInterrupt:
            if not self._catch_interrupt:
                raise
            return self._interrupted(), b"", b""
        return result.returncode, result.stdout, result.stderr

    def _resolved(self, cmd: list[str] | str, env: Mapping[str, str] | None) -> list[str] | str:
        """Return *cmd* with its executable resolved.

        A command line string is left as given on Windows, which parses it, and is split into
        words by `shlex` elsewhere, so the quotes in it keep their meaning.
        """
        if isinstance(cmd, str):
            return cmd if os.name == "nt" else self._resolved(shlex.split(cmd), env)
        resolved = list(cmd)
        resolved[0] = self.resolve_exe(cmd[0], env)
        return resolved


def _finish(cmd: list[str] | str, cwd: Path | None, env: Mapping[str, str] | None,
            timeout: float | None, *, input_text: str | None = None,
            **streams: Any) -> subprocess.CompletedProcess:
    """Run *cmd* to its end, or raise `subprocess.TimeoutExpired` with the output read until then.

    Under a *timeout* the processes the command started end with it, by `ProcessTree`. One that got
    away may hold a pipe open, so the output is read for K_DRAIN_SECONDS more and then given up.
    """
    if timeout is None:
        return subprocess.run(cmd, cwd=_cwd_text(cwd), env=env, input=input_text, **streams)
    from .process_tree import ProcessTree
    if input_text is not None:
        streams["stdin"] = subprocess.PIPE
    tree = ProcessTree(cmd, cwd=_cwd_text(cwd), env=env, **streams)
    with tree as process:
        try:
            stdout, stderr = process.communicate(input_text, timeout=timeout)
        except subprocess.TimeoutExpired as expired:
            tree.end()
            try:
                stdout, stderr = process.communicate(timeout=K_DRAIN_SECONDS)
            except subprocess.TimeoutExpired as late:
                stdout, stderr = (_decoded(read, streams) for read in (late.stdout, late.stderr))
            raise subprocess.TimeoutExpired(cmd, timeout, stdout, stderr) from expired
    return subprocess.CompletedProcess(cmd, process.returncode, stdout, stderr)


def _decoded(read: bytes | str | None, streams: Mapping[str, Any]) -> bytes | str | None:
    """Return what a `TimeoutExpired` holds as *streams* ask for it; Python leaves text undecoded."""
    if not streams.get("text") or not isinstance(read, bytes):
        return read
    return read.decode(streams.get("encoding") or locale.getencoding(), "replace")


def _program_of(cmd: list[str] | str) -> str:
    """Return the program a command names: its first word when it is a command line string."""
    if isinstance(cmd, str):
        words = cmd.split(maxsplit=1)
        return words[0] if words else cmd
    return cmd[0]


def _cwd_text(cwd: Path | None) -> str | None:
    """Return *cwd* as the text `subprocess` takes, or None for the current folder."""
    return None if cwd is None else str(cwd)


def timed_out_message(program: str, timeout: float | None) -> str:
    """Return the stderr a capture gives for a command stopped after *timeout* seconds."""
    if timeout is None:
        return f"'{program}' timed out"
    return f"'{program}' timed out after {timeout:g} s"


def not_found_message(program: str) -> str:
    """Return the stderr a capture gives for a *program* that is not on the path."""
    return f"Executable not found: '{program}'"


def did_not_run(program: str, exit_code: int, stderr: str) -> bool:
    """Return whether a capture of *program* never ran it to the end.

    A capture says so in two ways: the command outlived its timeout, or it could not start.
    """
    return exit_code == K_TIMEOUT_EXIT_CODE or stderr == not_found_message(program)
