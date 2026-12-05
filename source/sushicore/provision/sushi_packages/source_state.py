# source_state.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Hashes the source content of a library checkout, leaving out what does not change a build."""

from __future__ import annotations

import fnmatch
import hashlib
from pathlib import Path, PurePosixPath
from typing import Mapping, Protocol, Sequence, final

from ...proc import CommandRunner, did_not_run
from ...quiet_runner import quiet_runner
from ..closure import DEFAULT_FRAGMENT
from .package_error import PackageError

#: The top-level folders whose content never enters the hash, because no install copies it.
K_EXCLUDED_FOLDERS = ("applications", "build", "cli", "docs", "tests", "tools", ".github")

#: The files inside an excluded folder that still enter the hash, because they change a package.
K_KEPT_FILES = (DEFAULT_FRAGMENT,)

#: The prefix of the build folders that never enter the hash, such as ``build-asan``.
K_BUILD_PREFIX = "build-"

#: The suffix of the pages that never enter the hash.
K_PAGE_SUFFIX = ".md"


class ISourceInspector(Protocol):
    """What the source hash asks a checkout."""

    def files(self, checkout: Path) -> list[Path]:
        """Return the tracked and the untracked, not ignored files, relative to *checkout*."""


@final
class MemoryInspector:
    """Lists the files it was given for a checkout, as git would, and runs nothing.

    Attributes:
        listing: The files, relative to the checkout, of each checkout it knows; a test adds
            a file by appending to the list of a checkout.
    """

    def __init__(self, listing: Mapping[Path, list[Path]]) -> None:
        """Keep a copy of *listing*."""
        self.listing = dict(listing)

    def files(self, checkout: Path) -> list[Path]:
        """Return the files listed for *checkout*.

        Raises:
            PackageError: *checkout* is not in the listing, as a folder that is no repository.
        """
        if checkout not in self.listing:
            raise PackageError(f"{checkout} is not a git checkout, so its source is unknown.")
        return sorted(self.listing[checkout])


@final
class GitSourceInspector:
    """Asks the git on PATH."""

    def __init__(self, runner: CommandRunner | None = None) -> None:
        """Bind the runner that starts git; the quiet runner when ``None``."""
        self._runner = runner if runner is not None else quiet_runner()

    def files(self, checkout: Path) -> list[Path]:
        """Run ``git ls-files --cached --others --exclude-standard -z``.

        Raises:
            PackageError: *checkout* is not a git repository, or git cannot run.
        """
        command = ["git", "-C", str(checkout), "ls-files", "--cached", "--others",
                   "--exclude-standard", "-z"]
        code, stdout, stderr = self._runner.capture_bytes(command)
        reason = stderr.decode("utf-8", "replace")
        if did_not_run("git", code, reason):
            raise PackageError(f"git cannot run in {checkout}: {reason}")
        if code != 0:
            raise PackageError(f"{checkout} is not a git checkout, so its source is unknown.")
        names = stdout.decode("utf-8", "replace").split("\0")
        return sorted({Path(name) for name in names if name})


def is_excluded(relative: Path, excludes: Sequence[str]) -> bool:
    """Report whether *relative* stays out of the hash.

    The built-in exclusions are the folders of :data:`K_EXCLUDED_FOLDERS`, ``build-*/`` and every
    ``*.md``; a file of :data:`K_KEPT_FILES` stays in. An entry of *excludes* ending in ``/`` is
    a folder prefix; any other entry is a glob over the path.
    """
    posix = PurePosixPath(relative.as_posix())
    if posix.as_posix() in K_KEPT_FILES:
        return False
    first = posix.parts[0] if posix.parts else ""
    if first in K_EXCLUDED_FOLDERS and len(posix.parts) > 1:
        return True
    if first.startswith(K_BUILD_PREFIX) and len(posix.parts) > 1:
        return True
    if posix.suffix == K_PAGE_SUFFIX:
        return True
    text = posix.as_posix()
    return any(text.startswith(entry) if entry.endswith("/") else fnmatch.fnmatch(text, entry)
               for entry in excludes)


def describe_source(checkout: Path, inspector: ISourceInspector,
                    excludes: Sequence[str] = ()) -> str:
    """Return the SHA-256, as hex, of the path and bytes of the source files of *checkout*.

    Args:
        excludes: The ``package_exclude`` entries of the library's fragment.

    Raises:
        PackageError: *checkout* is not a git repository, or a file cannot be read.
    """
    digest = hashlib.sha256()
    for relative in inspector.files(checkout):
        if is_excluded(relative, excludes):
            continue
        path = checkout / relative
        if not path.is_file():
            continue
        try:
            content = path.read_bytes()
        except OSError as exc:
            raise PackageError(f"cannot read {path}: {exc}") from exc
        digest.update(relative.as_posix().encode("utf-8") + b"\0")
        digest.update(len(content).to_bytes(8, "little") + content)
    return digest.hexdigest()
