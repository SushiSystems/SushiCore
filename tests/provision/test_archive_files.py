# test_archive_files.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Downloaded archives unpack whole or in part, and never outside their folder."""

from __future__ import annotations

import io
import os
import tarfile
import zipfile
from pathlib import Path

import pytest

from sushicore.provision.archive_files import ArchiveError, unpack_archive, unpack_files

pytestmark = pytest.mark.medium


def _write_zip(path: Path, files: dict[str, bytes]) -> Path:
    """Write a zip of *files* at *path*."""
    with zipfile.ZipFile(path, "w") as bundle:
        for name, content in files.items():
            bundle.writestr(name, content)
    return path


def _write_tar(path: Path, files: dict[str, bytes]) -> Path:
    """Write a tar of *files* at *path*, compressed as its suffix says, every file executable."""
    with tarfile.open(path, f"w:{path.suffix.lstrip('.')}") as bundle:
        for name, content in files.items():
            member = tarfile.TarInfo(name)
            member.size, member.mode = len(content), 0o755
            bundle.addfile(member, io.BytesIO(content))
    return path


K_KINDS = [(_write_zip, "a.zip"), (_write_tar, "a.tar.gz"), (_write_tar, "a.tar.xz")]


@pytest.mark.parametrize(("write", "name"), K_KINDS)
def test_an_archive_unpacks_with_its_folders(tmp_path, write, name):
    """Check that every file reaches the folder it has in the archive."""
    archive = write(tmp_path / name, {"bin/tool": b"tool", "readme": b"text"})
    unpack_archive(archive, tmp_path / "out")
    assert (tmp_path / "out/bin/tool").read_bytes() == b"tool"
    assert (tmp_path / "out/readme").read_bytes() == b"text"


@pytest.mark.parametrize(("write", "name"), K_KINDS)
def test_a_path_that_leaves_the_folder_is_refused(tmp_path, write, name):
    """Check that no file is written beside the folder."""
    archive = write(tmp_path / name, {"../escaped": b"no"})
    with pytest.raises(ArchiveError):
        unpack_archive(archive, tmp_path / "out")
    assert not (tmp_path / "escaped").exists()


@pytest.mark.parametrize("unpack", [
    lambda archive, out: unpack_archive(archive, out),
    lambda archive, out: unpack_files(archive, {"bin/tool": out / "tool"}),
], ids=["whole", "in part"])
def test_a_damaged_archive_is_named(tmp_path, unpack):
    """Check that the error names the file and not the reader's exception."""
    archive = tmp_path / "broken.tar.gz"
    archive.write_bytes(b"no archive")
    with pytest.raises(ArchiveError, match="broken.tar.gz"):
        unpack(archive, tmp_path / "out")


@pytest.mark.parametrize(("write", "name"), K_KINDS)
def test_named_files_are_taken_from_below_the_top_folder(tmp_path, write, name):
    """Check that the asked file is copied and its neighbour is not."""
    archive = write(tmp_path / name, {"release-1/bin/tool": b"tool", "release-1/bin/other": b"other"})
    unpack_files(archive, {"bin/tool": tmp_path / "out" / "bin" / "tool"})
    assert (tmp_path / "out/bin/tool").read_bytes() == b"tool"
    assert [path.name for path in (tmp_path / "out").rglob("*") if path.is_file()] == ["tool"]


def test_a_file_the_archive_lacks_is_named(tmp_path):
    """Check that a release without an asked file does not pass as unpacked."""
    archive = _write_zip(tmp_path / "a.zip", {"release-1/bin/tool": b"tool"})
    with pytest.raises(ArchiveError, match="lib/missing"):
        unpack_files(archive, {"bin/tool": tmp_path / "tool", "lib/missing": tmp_path / "missing"})


@pytest.mark.skipif(os.name == "nt", reason="Windows keeps no executable mode")
def test_a_copied_file_keeps_its_mode(tmp_path):
    """Check that a program taken from a tar can be run."""
    archive = _write_tar(tmp_path / "a.tar.gz", {"release-1/tool": b"tool"})
    unpack_files(archive, {"tool": tmp_path / "tool"})
    assert os.access(tmp_path / "tool", os.X_OK)
