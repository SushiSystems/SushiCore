# package_mirror.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The folder a consumer's flags name: its own copy of the package its closure chose."""

from __future__ import annotations

import filecmp
import os
import shutil
from pathlib import Path
from typing import Protocol, final

from .. import links

#: What the folder name starts with, so a package digest folder is never taken for a mirror.
K_MARK = "@"

#: The file inside a mirror that names the digest its files were copied from.
K_DIGEST_FILE = ".package_digest"

#: The end of the name a file is copied to before it is renamed over its old copy.
K_STAGING_SUFFIX = ".new"


class ILinkStore(Protocol):
    """Moves the per-consumer folders and says which digests they hold."""

    def point(self, name: str, config: str, consumer: str, target: Path) -> Path:
        """Make the folder of *consumer* hold *target*, and return the folder."""

    def targets(self, name: str) -> set[str]:
        """Return the digests, as folder names, that any consumer's folder of *name* holds."""

    def current(self, name: str, config: str, consumer: str) -> str | None:
        """Return the digest the folder of *consumer* holds now, or None when it holds none."""


@final
class MemoryLinks:
    """Keeps the folders in a dictionary and touches no file.

    Args:
        error: What :meth:`point` raises; None for a store that always succeeds.
    """

    def __init__(self, error: OSError | None = None) -> None:
        """Start with no folder."""
        self._error = error
        self._links: dict[Path, Path] = {}

    def point(self, name: str, config: str, consumer: str, target: Path) -> Path:
        """Keep the folder of *consumer* holding *target*, and return its path.

        Raises:
            OSError: The store was made to fail.
        """
        if self._error is not None:
            raise self._error
        folder = Path(name) / f"{K_MARK}{config}-{consumer}"
        self._links[folder] = target
        return folder

    def targets(self, name: str) -> set[str]:
        """Return the folder names the folders of *name* hold."""
        return {target.name for folder, target in self._links.items()
                if folder.parent.name == name}

    def current(self, name: str, config: str, consumer: str) -> str | None:
        """Return the folder name the folder of *consumer* holds, or None."""
        target = self._links.get(Path(name) / f"{K_MARK}{config}-{consumer}")
        return None if target is None else target.name


@final
class PackageMirror:
    """Keeps one copy of a package per consumer under ``<packages>/<name>/``.

    A build tool decides what to compile again by comparing the modification time of a header
    with that of the object compiled from it. A package folder is shared by every consumer, so
    no time in it is right for all of them. A consumer's own copy is: a file whose bytes did not
    change keeps the time it had, and a file that changed is copied in with the time of the copy.
    Moving a consumer to another digest therefore compiles again only what includes a changed
    file, and the consumer's build tree is never cleaned for it.
    """

    def __init__(self, root: Path) -> None:
        """Bind the mirrors to the packages folder.

        Args:
            root: The ``<home>/packages`` folder.
        """
        self._root = root

    def path(self, name: str, config: str, consumer: str) -> Path:
        """Return ``<root>/<name>/@<config>-<consumer>``."""
        return self._root / name / f"{K_MARK}{config}-{consumer}"

    def point(self, name: str, config: str, consumer: str, target: Path) -> Path:
        """Make the copy of *consumer* hold the files of *target*, and return the copy.

        A copy that already holds *target*'s digest is left as it is. A directory link left by
        an earlier version becomes a copy of the folder it named, with that folder's times, so
        the move to *target* compiles again only what changed between the two. The caller holds
        the link lock.

        Raises:
            OSError: A file cannot be read, copied or removed, such as a library a running
                program holds open; the copy keeps the digest it held, so the next call retries.
        """
        mirror = self.path(name, config, consumer)
        mirror.parent.mkdir(parents=True, exist_ok=True)
        if links.is_dir_link(mirror):
            self._adopt_link(mirror)
        if self._held_digest(mirror) == target.name:
            return mirror
        mirror.mkdir(exist_ok=True)
        self._copy_changed(target, mirror)
        self._remove_absent(target, mirror)
        self._write_digest(mirror, target.name)
        return mirror

    def current(self, name: str, config: str, consumer: str) -> str | None:
        """Return the digest the copy of *consumer* holds now, or None when there is no copy."""
        return self._held_digest(self.path(name, config, consumer))

    def targets(self, name: str) -> set[str]:
        """Return the digests, as folder names, that any copy of *name* holds."""
        folder = self._root / name
        if not folder.is_dir():
            return set()
        found = set()
        for entry in folder.iterdir():
            if entry.name.startswith(K_MARK):
                digest = self._held_digest(entry)
                if digest is not None:
                    found.add(digest)
        return found

    def _adopt_link(self, mirror: Path) -> None:
        """Replace the directory link *mirror* with a copy of what it named, times kept."""
        named = links.link_target(mirror)
        links.remove_dir_link(mirror)
        mirror.mkdir()
        if named is None or not named.is_dir():
            return
        shutil.copytree(named, mirror, dirs_exist_ok=True)
        self._write_digest(mirror, named.name)

    @staticmethod
    def _held_digest(mirror: Path) -> str | None:
        """Return the digest *mirror* holds: its digest file, or the folder a link names."""
        if links.is_dir_link(mirror):
            named = links.link_target(mirror)
            return None if named is None else named.name
        try:
            digest = (mirror / K_DIGEST_FILE).read_text(encoding="utf-8").strip()
        except OSError:
            return None
        return digest or None

    @staticmethod
    def _copy_changed(source: Path, mirror: Path) -> None:
        """Copy each file of *source* whose bytes differ from its copy in *mirror*.

        A changed file is copied beside its old copy and renamed over it, so a reader sees the
        old bytes or the new ones; it takes the time of the copy.
        """
        for folder, _folders, names in os.walk(source):
            for file_name in names:
                original = Path(folder) / file_name
                copy = mirror / original.relative_to(source)
                if _holds_same_bytes(original, copy):
                    continue
                copy.parent.mkdir(parents=True, exist_ok=True)
                staged = copy.with_name(copy.name + K_STAGING_SUFFIX)
                shutil.copyfile(original, staged)
                os.replace(staged, copy)

    @staticmethod
    def _remove_absent(source: Path, mirror: Path) -> None:
        """Remove each file and folder of *mirror* that *source* lacks, keeping the digest file."""
        for folder, folders, names in os.walk(mirror, topdown=False):
            relative = Path(folder).relative_to(mirror)
            for file_name in names:
                if relative == Path(".") and file_name == K_DIGEST_FILE:
                    continue
                if not (source / relative / file_name).is_file():
                    (Path(folder) / file_name).unlink()
            for sub in folders:
                if not (source / relative / sub).is_dir():
                    (Path(folder) / sub).rmdir()

    @staticmethod
    def _write_digest(mirror: Path, digest: str) -> None:
        """Record *digest* as what *mirror* holds, replacing the record in one rename."""
        staged = mirror / (K_DIGEST_FILE + K_STAGING_SUFFIX)
        staged.write_text(digest, encoding="utf-8")
        os.replace(staged, mirror / K_DIGEST_FILE)


def sync_tree_changed(source: Path, destination: Path) -> None:
    """Copy only byte-changed files from *source* into *destination* and remove absent ones.

    Files whose content is identical keep their existing modification timestamps so downstream
    build trees do not recompile unchanged headers.
    """
    destination.mkdir(parents=True, exist_ok=True)
    PackageMirror._copy_changed(source, destination)
    PackageMirror._remove_absent(source, destination)


def _holds_same_bytes(original: Path, copy: Path) -> bool:
    """Report whether *copy* is a file with the bytes of *original*: sizes first, then content."""
    if not copy.is_file():
        return False
    if copy.stat().st_size != original.stat().st_size:
        return False
    return filecmp.cmp(original, copy, shallow=False)
