# debian_package.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Builds Debian packages in memory for tests, as deb(5) lays them out."""

from __future__ import annotations

import io
import tarfile
from collections.abc import Mapping


def tar_gz(files: Mapping[str, bytes]) -> bytes:
    """Returns a compressed archive of *files* by path."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as bundle:
        for name, data in files.items():
            member = tarfile.TarInfo(name)
            member.size = len(data)
            bundle.addfile(member, io.BytesIO(data))
    return buffer.getvalue()


def ar_archive(members: Mapping[str, bytes]) -> bytes:
    """Returns an archive of *members*, each after its 60-byte header and on an even offset."""
    archive = b"!<arch>\n"
    for name, data in members.items():
        header = f"{name:<16}{0:<12}{0:<6}{0:<6}{100644:<8}{len(data):<10}`\n".encode("ascii")
        archive += header + data + b"\n" * (len(data) % 2)
    return archive


def debian_package(files: Mapping[str, bytes]) -> bytes:
    """Returns a package that installs *files*, its control member of an odd length before them."""
    return ar_archive({"debian-binary": b"2.0\n", "control.tar.gz": b"odd",
                       "data.tar.gz": tar_gz(files)})
