# library_cli.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the command line in a library's checkout and how to run it without installing it."""

from __future__ import annotations

import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Protocol, final

from .package_error import PackageError

#: The folder of a checkout that holds its CLI.
K_CLI_FOLDER = "cli"

#: The file that declares the commands of the CLI.
K_PROJECT_FILE = "pyproject.toml"

#: Calls the function of an entry point under the name of its command.
K_CALL = ("import sys; from importlib import import_module; sys.argv[0] = {name!r}; "
          "sys.exit(import_module({module!r}).{function}())")


@final
@dataclass(frozen=True, slots=True)
class LibraryCli:
    """The command of a library, run from its checkout."""

    #: The name a person types, such as ``sl``.
    name: str
    #: What starts the command; its arguments follow.
    command: tuple[str, ...]
    #: The folder its package is imported from.
    source: Path


class ILibraryCliFinder(Protocol):
    """Finds the command of a library."""

    def find(self, checkout: Path, name: str) -> LibraryCli:
        """Return the command *name* of *checkout*; raise :class:`PackageError` without one."""


@final
class CheckoutCliFinder:
    """Reads the entry point from ``cli/pyproject.toml`` of the checkout.

    The command runs in this interpreter, so the library's CLI needs no install and is always the
    one of the checkout being built, whatever a command of that name on the path is.
    """

    def __init__(self, interpreter: str = sys.executable) -> None:
        """Bind the finder to the *interpreter* that runs the commands."""
        self._interpreter = interpreter

    def find(self, checkout: Path, name: str) -> LibraryCli:
        """Return the command *name* declared in the checkout.

        Raises:
            PackageError: The file is missing or unreadable, or declares no such command.
        """
        source = checkout / K_CLI_FOLDER
        module, function = self._entry_point(source / K_PROJECT_FILE, name)
        call = K_CALL.format(name=name, module=module, function=function)
        # -P keeps the folder the command runs in out of the import path.
        return LibraryCli(name, (self._interpreter, "-P", "-c", call), source)

    @staticmethod
    def _entry_point(project: Path, name: str) -> tuple[str, str]:
        """Return the module and the function behind the command *name* of *project*."""
        try:
            table = tomllib.loads(project.read_text(encoding="utf-8")).get("project", {})
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
            raise PackageError(f"cannot read the CLI of the library in {project}: {exc}") from exc
        module, _, function = table.get("scripts", {}).get(name, "").partition(":")
        if not module or not all(part.isidentifier() for part in function.strip().split(".")):
            raise PackageError(
                f"{project} declares no command {name!r} under [project.scripts], and the "
                f"library's fragment names it as its `cli`.")
        return module.strip(), function.strip()


@final
class MemoryCliFinder:
    """Finds nothing on disk: it answers from a table of commands, and with the name itself.

    Args:
        commands: What starts a command, by its name; the name alone when absent.
    """

    def __init__(self, commands: Mapping[str, tuple[str, ...]] | None = None) -> None:
        """Keep the *commands*."""
        self._commands = dict(commands or {})

    def find(self, checkout: Path, name: str) -> LibraryCli:
        """Return the command *name*, imported from the ``cli`` folder of *checkout*."""
        return LibraryCli(name, self._commands.get(name, (name,)), checkout / K_CLI_FOLDER)
