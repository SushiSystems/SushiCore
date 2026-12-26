# deb_archive.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads the files a Debian package installs, on any operating system.

A ``.deb`` is an ``ar`` archive with a ``data.tar`` inside, compressed as its suffix says.
"""

from __future__ import annotations

import io
import tarfile

from ...errors import SushiCoreError

K_AR_MAGIC = b"!<arch>\n"

#: Bytes of the header before each member of an ``ar`` archive.
K_HEADER_BYTES = 60


class DebArchiveError(SushiCoreError, ValueError):
    """The bytes are not a Debian package this reader understands."""


def _data_member(content: bytes) -> bytes:
    """Return the ``data.tar`` member of the package.

    Raises:
        DebArchiveError: *content* is no ``ar`` archive or holds no such member.
    """
    if not content.startswith(K_AR_MAGIC):
        raise DebArchiveError("it is no Debian package")
    offset = len(K_AR_MAGIC)
    while offset + K_HEADER_BYTES <= len(content):
        header = content[offset:offset + K_HEADER_BYTES]
        name, size_text = header[:16].decode("ascii", "replace").strip(), header[48:58]
        try:
            size = int(size_text)
        except ValueError as error:
            raise DebArchiveError("a member states no size") from error
        start = offset + K_HEADER_BYTES
        if name.startswith("data.tar"):
            return content[start:start + size]
        # Members start on even offsets.
        offset = start + size + size % 2
    raise DebArchiveError("it holds no data.tar")


def read_deb_files(content: bytes) -> dict[str, bytes]:
    """Return each regular file the package installs, by its path without a leading ``./``.

    Raises:
        DebArchiveError: The package or the archive inside it cannot be read.
    """
    try:
        with tarfile.open(fileobj=io.BytesIO(_data_member(content)), mode="r:*") as bundle:
            return {member.name.removeprefix("./"): opened.read()
                    for member in bundle.getmembers()
                    if member.isfile() and (opened := bundle.extractfile(member)) is not None}
    except (tarfile.TarError, OSError, EOFError) as error:
        raise DebArchiveError(f"its data.tar cannot be read: {error}") from error
