# archive_files.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Unpacks a downloaded zip or tar, whole or a few of its files."""

from __future__ import annotations

import lzma
import posixpath
import shutil
import tarfile
import typing
import zipfile
import zlib
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path, PurePosixPath

from ..errors import SushiCoreError

#: What reading a damaged archive raises, by the module that reads it.
_K_DAMAGE = (zipfile.BadZipFile, tarfile.TarError, lzma.LZMAError, zlib.error, EOFError)

#: A file of an archive: its path below the top folder, its content and its mode, if one is kept.
_OpenFile: typing.TypeAlias = tuple[str, typing.IO[bytes], int | None]


class ArchiveError(SushiCoreError, RuntimeError):
    """Reports an archive that is damaged, leaves its folder or lacks a file."""


def unpack_archive(archive: Path, dest: Path) -> None:
    """Unpack *archive*, a zip or a tar of any compression, into the folder *dest*.

    Raises:
        ArchiveError: The archive is damaged or holds a path that leaves *dest*.
        OSError: A file could not be written.
    """
    dest.mkdir(parents=True, exist_ok=True)
    with _named_damage(archive):
        if zipfile.is_zipfile(archive):
            _unpack_zip(archive, dest)
        else:
            _unpack_tar(archive, dest)


def unpack_files(archive: Path, files: Mapping[str, Path]) -> None:
    """Copy the *files* out of *archive*, whose content lies in one top folder.

    A copy keeps the file mode a tar records.

    Args:
        files: The path of each file below the top folder, and where its copy goes.

    Raises:
        ArchiveError: The archive is damaged or does not hold every file.
        OSError: A file could not be written.
    """
    missing = set(files)
    with _named_damage(archive):
        read = _zip_files if zipfile.is_zipfile(archive) else _tar_files
        for name, source, mode in read(archive, files):
            files[name].parent.mkdir(parents=True, exist_ok=True)
            with open(files[name], "wb") as copy:
                shutil.copyfileobj(source, copy)
            if mode is not None:
                files[name].chmod(mode)
            missing.discard(name)
            if not missing:
                return
    raise ArchiveError(f"{archive.name} holds no {', '.join(sorted(missing))}")


@contextmanager
def _named_damage(archive: Path) -> Iterator[None]:
    """Raise what the readers call damage as an ArchiveError that names *archive*."""
    try:
        yield
    except _K_DAMAGE as error:
        raise ArchiveError(f"{archive.name} could not be read: {error}") from error


def _unpack_zip(archive: Path, dest: Path) -> None:
    """Unpack a zip into *dest*, refusing a path that leaves it."""
    with zipfile.ZipFile(archive) as bundle:
        for member in bundle.namelist():
            parts = PurePosixPath(member.replace("\\", "/")).parts
            if member.startswith(("/", "\\")) or ":" in member or ".." in parts:
                raise ArchiveError(f"{archive.name} holds an unsafe path {member}")
        bundle.extractall(dest)


def _unpack_tar(archive: Path, dest: Path) -> None:
    """Unpack a tar into *dest*, refusing a path that leaves it."""
    with tarfile.open(archive) as bundle:
        if hasattr(tarfile, "data_filter"):
            bundle.extractall(dest, filter=_plain_member)
            return
        members = bundle.getmembers()
        for member in members:
            member.name = posixpath.normpath(member.name)
            if not (dest / member.name).resolve().is_relative_to(dest.resolve()):
                raise ArchiveError(f"{archive.name} holds an unsafe path {member.name}")
        bundle.extractall(dest, [member for member in members if member.name != "."])


def _plain_member(member: tarfile.TarInfo, dest: str) -> tarfile.TarInfo | None:
    """Return *member* checked by ``data_filter`` and without the ``./`` a long path refuses."""
    name = posixpath.normpath(member.name)
    return None if name == "." else tarfile.data_filter(member.replace(name=name, deep=False), dest)


def _below_top(name: str) -> str:
    """Return the path *name* without its first folder."""
    return "/".join(PurePosixPath(posixpath.normpath(name)).parts[1:])


def _zip_files(archive: Path, wanted: typing.Container[str]) -> Iterator[_OpenFile]:
    """Give each *wanted* file of a zip, which records no mode."""
    with zipfile.ZipFile(archive) as bundle:
        for entry in bundle.infolist():
            name = _below_top(entry.filename)
            if name in wanted and not entry.is_dir():
                with bundle.open(entry) as source:
                    yield name, source, None


def _tar_files(archive: Path, wanted: typing.Container[str]) -> Iterator[_OpenFile]:
    """Give each *wanted* file of a tar with its mode."""
    with tarfile.open(archive) as bundle:
        for member in bundle:
            name = _below_top(member.name)
            source = bundle.extractfile(member) if name in wanted and member.isfile() else None
            if source is not None:
                yield name, source, member.mode & 0o777
