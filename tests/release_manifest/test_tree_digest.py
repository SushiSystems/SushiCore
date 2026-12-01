# test_tree_digest.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the digests of a release tree and the comparison with recorded ones."""

import hashlib

import pytest

from sushicore.release_manifest.errors import FileDifference, FileProblem
from sushicore.release_manifest.file_digest import FileDigest
from sushicore.release_manifest.tree_digest import (
    digest_file,
    digest_tree,
    tree_differences,
    tree_problems,
)

pytestmark = pytest.mark.medium


def _tree(root):
    """Writes two files under *root* and returns it."""
    (root / "bin").mkdir()
    (root / "bin" / "b.dll").write_bytes(b"library")
    (root / "a.txt").write_bytes(b"text")
    return root


def test_a_file_digest_is_the_sha256_of_its_bytes(tmp_path):
    (tmp_path / "a.txt").write_bytes(b"text")

    assert digest_file(tmp_path / "a.txt") == hashlib.sha256(b"text").hexdigest()


def test_a_tree_is_digested_file_by_file_sorted_by_posix_path(tmp_path):
    digests = digest_tree(_tree(tmp_path))

    assert [entry.path for entry in digests] == ["a.txt", "bin/b.dll"]
    assert digests[1] == FileDigest("bin/b.dll", hashlib.sha256(b"library").hexdigest(), 7)


def test_a_skipped_path_is_left_out(tmp_path):
    assert [entry.path for entry in digest_tree(_tree(tmp_path), skipped=("a.txt",))] == \
        ["bin/b.dll"]


def test_an_unchanged_tree_has_no_problem(tmp_path):
    recorded = digest_tree(_tree(tmp_path))

    assert tree_problems(tmp_path, recorded) == []


def test_a_missing_a_changed_and_an_extra_file_are_each_named(tmp_path):
    recorded = digest_tree(_tree(tmp_path))
    (tmp_path / "a.txt").unlink()
    (tmp_path / "bin" / "b.dll").write_bytes(b"librarx")
    (tmp_path / "new.bin").write_bytes(b"new")

    assert tree_problems(tmp_path, recorded) == [
        "a.txt: missing", "new.bin: not named by the manifest", "bin/b.dll: changed"]


def test_differences_are_records_of_path_and_difference(tmp_path):
    recorded = digest_tree(_tree(tmp_path))
    (tmp_path / "a.txt").unlink()
    (tmp_path / "new.bin").write_bytes(b"new")

    assert tree_differences(tmp_path, recorded) == (
        FileProblem("a.txt", FileDifference.MISSING),
        FileProblem("new.bin", FileDifference.UNNAMED))


def test_an_excused_file_the_record_omits_is_not_a_difference(tmp_path):
    recorded = digest_tree(_tree(tmp_path))
    (tmp_path / "log.txt").write_bytes(b"log")

    assert tree_differences(tmp_path, recorded, excused=lambda path: path == "log.txt") == ()


def test_an_excused_file_the_record_names_is_still_compared(tmp_path):
    recorded = digest_tree(_tree(tmp_path))
    (tmp_path / "a.txt").write_bytes(b"edited")

    assert tree_differences(tmp_path, recorded, excused=lambda path: True) == (
        FileProblem("a.txt", FileDifference.CHANGED),)
