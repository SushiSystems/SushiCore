# test_package_mirror.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for the per-consumer copy of a package."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from sushicore.provision import links
from sushicore.provision.sushi_packages.package_mirror import K_DIGEST_FILE, PackageMirror

#: A modification time well before any file this test writes, in nanoseconds.
K_OLD_TIME = 1_000_000_000 * 1_000_000_000


def _package(root: Path, digest: str, files: dict[str, str]) -> Path:
    """Write a package folder of sushiruntime named *digest* holding *files*."""
    folder = root / "sushiruntime" / digest
    for relative, text in files.items():
        path = folder / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _age(folder: Path) -> None:
    """Give every file under *folder* the old time."""
    for current, _folders, names in os.walk(folder):
        for name in names:
            os.utime(Path(current) / name, ns=(K_OLD_TIME, K_OLD_TIME))


def _time(path: Path) -> int:
    """Return the modification time of *path* in nanoseconds."""
    return path.stat().st_mtime_ns


@pytest.mark.small
def test_the_name_has_config_and_consumer():
    """Check the shape of the copy's name."""
    path = PackageMirror(Path("packages")).path("sushiruntime", "c1", "sushiai")
    assert path.name == "@c1-sushiai"


@pytest.mark.medium
def test_a_first_point_copies_every_file_and_records_the_digest(tmp_path):
    """Check that a new copy holds the package's files and names its digest."""
    root = tmp_path / "packages"
    first = _package(root, "d1", {"prefix/include/a.hpp": "a", "prefix/lib/x.lib": "x"})
    mirror = PackageMirror(root).point("sushiruntime", "c1", "sushiai", first)
    assert (mirror / "prefix/include/a.hpp").read_text(encoding="utf-8") == "a"
    assert (mirror / "prefix/lib/x.lib").read_text(encoding="utf-8") == "x"
    assert PackageMirror(root).current("sushiruntime", "c1", "sushiai") == "d1"


@pytest.mark.medium
def test_an_unchanged_file_keeps_its_time_when_the_digest_moves(tmp_path):
    """Check that a header with the same bytes in the new package is not touched."""
    root = tmp_path / "packages"
    first = _package(root, "d1", {"prefix/include/a.hpp": "same"})
    second = _package(root, "d2", {"prefix/include/a.hpp": "same"})
    mirror_store = PackageMirror(root)
    mirror = mirror_store.point("sushiruntime", "c1", "sushiai", first)
    _age(mirror)
    mirror_store.point("sushiruntime", "c1", "sushiai", second)
    assert _time(mirror / "prefix/include/a.hpp") == K_OLD_TIME


@pytest.mark.medium
def test_a_changed_file_takes_the_new_bytes_and_a_newer_time(tmp_path):
    """Check that a header whose bytes differ is copied in with the time of the copy."""
    root = tmp_path / "packages"
    first = _package(root, "d1", {"prefix/include/a.hpp": "old"})
    second = _package(root, "d2", {"prefix/include/a.hpp": "new"})
    mirror_store = PackageMirror(root)
    mirror = mirror_store.point("sushiruntime", "c1", "sushiai", first)
    _age(mirror)
    mirror_store.point("sushiruntime", "c1", "sushiai", second)
    header = mirror / "prefix/include/a.hpp"
    assert header.read_text(encoding="utf-8") == "new"
    assert _time(header) > K_OLD_TIME


@pytest.mark.medium
def test_a_file_the_new_package_lacks_is_removed(tmp_path):
    """Check that a header and a folder gone from the package leave the copy."""
    root = tmp_path / "packages"
    first = _package(root, "d1", {"prefix/include/a.hpp": "a", "prefix/old/b.hpp": "b"})
    second = _package(root, "d2", {"prefix/include/a.hpp": "a"})
    mirror_store = PackageMirror(root)
    mirror = mirror_store.point("sushiruntime", "c1", "sushiai", first)
    mirror_store.point("sushiruntime", "c1", "sushiai", second)
    assert not (mirror / "prefix/old").exists()
    assert (mirror / K_DIGEST_FILE).read_text(encoding="utf-8") == "d2"


@pytest.mark.medium
def test_two_consumers_keep_copies_of_their_own(tmp_path):
    """Check that each consumer's copy holds its own digest and targets lists both."""
    root = tmp_path / "packages"
    first = _package(root, "d1", {"prefix/include/a.hpp": "1"})
    second = _package(root, "d2", {"prefix/include/a.hpp": "2"})
    mirror_store = PackageMirror(root)
    mirror_store.point("sushiruntime", "c1", "sushiai", first)
    mirror_store.point("sushiruntime", "c1", "sushiengine", second)
    assert mirror_store.targets("sushiruntime") == {"d1", "d2"}


@pytest.mark.medium
def test_a_point_at_the_held_digest_touches_no_file(tmp_path):
    """Check that a copy already holding the digest is left as it is."""
    root = tmp_path / "packages"
    first = _package(root, "d1", {"prefix/include/a.hpp": "a"})
    mirror_store = PackageMirror(root)
    mirror = mirror_store.point("sushiruntime", "c1", "sushiai", first)
    _age(mirror)
    (first / "prefix/include/a.hpp").write_text("changed under the digest", encoding="utf-8")
    mirror_store.point("sushiruntime", "c1", "sushiai", first)
    assert (mirror / "prefix/include/a.hpp").read_text(encoding="utf-8") == "a"


@pytest.mark.medium
def test_a_link_left_by_an_earlier_version_becomes_a_copy_with_its_times(tmp_path):
    """Check that the move from a directory link keeps the times the consumer compiled against."""
    root = tmp_path / "packages"
    first = _package(root, "d1", {"prefix/include/a.hpp": "same", "prefix/include/b.hpp": "old"})
    second = _package(root, "d2", {"prefix/include/a.hpp": "same", "prefix/include/b.hpp": "new"})
    _age(first)
    mirror_store = PackageMirror(root)
    old_link = mirror_store.path("sushiruntime", "c1", "sushiai")
    links.make_dir_link(old_link, first)
    assert mirror_store.current("sushiruntime", "c1", "sushiai") == "d1"
    mirror = mirror_store.point("sushiruntime", "c1", "sushiai", second)
    assert not links.is_dir_link(mirror)
    assert _time(mirror / "prefix/include/a.hpp") == K_OLD_TIME
    assert _time(mirror / "prefix/include/b.hpp") > K_OLD_TIME
    assert (first / "prefix/include/b.hpp").read_text(encoding="utf-8") == "old"


@pytest.mark.medium
def test_targets_counts_only_entries_that_carry_the_mark(tmp_path):
    """Check that a folder without the mark beside the copies is not a target."""
    root = tmp_path / "packages"
    first = _package(root, "d1", {"a.hpp": "a"})
    mirror_store = PackageMirror(root)
    mirror_store.point("sushiruntime", "c1", "sushiai", first)
    plain = root / "sushiruntime" / "plain"
    plain.mkdir()
    (plain / K_DIGEST_FILE).write_text("d9", encoding="utf-8")
    assert mirror_store.targets("sushiruntime") == {"d1"}


@pytest.mark.medium
def test_targets_of_an_unknown_library_is_empty(tmp_path):
    """Check that a library with no folder has no targets."""
    assert PackageMirror(tmp_path / "packages").targets("sushilog") == set()
