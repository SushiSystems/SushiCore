# test_built_digests.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for the record of the package digests a build tree was compiled against."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.sushi_packages.built_digests import DigestRecord, MemoryDigestRecord

K_FILE = ".consumer_package_digests.json"


@pytest.mark.medium
def test_saved_digests_are_read_back_and_the_tree_is_made(tmp_path):
    """Check a round trip into a tree that did not exist."""
    tree = tmp_path / "a" / "build"
    DigestRecord(K_FILE).save(tree, {"sushilog": "a1", "sushiruntime": "b2"})
    assert DigestRecord(K_FILE).read(tree) == {"sushilog": "a1", "sushiruntime": "b2"}


@pytest.mark.medium
def test_a_tree_without_the_file_records_nothing(tmp_path):
    """Check the missing file."""
    assert DigestRecord(K_FILE).read(tmp_path) is None


@pytest.mark.medium
@pytest.mark.parametrize("text", ["not json", '["a"]', '{"a": 1}'])
def test_a_file_that_is_not_a_map_of_texts_records_nothing(tmp_path, text):
    """Check that a bad file never raises and counts as no record."""
    (tmp_path / K_FILE).write_text(text, encoding="utf-8")
    assert DigestRecord(K_FILE).read(tmp_path) is None


@pytest.mark.medium
def test_the_digests_of_a_module_are_kept_in_the_file_its_cli_names(tmp_path):
    """Check that a module's record lands in ``.<module>_package_digests.json``."""
    DigestRecord.for_module("sushidsp").save(tmp_path, {"sushilog": "a1"})
    assert DigestRecord(".sushidsp_package_digests.json").read(tmp_path) == {"sushilog": "a1"}


@pytest.mark.small
def test_the_memory_record_keeps_a_copy_per_tree():
    """Check that the memory twin answers what it was given and nothing for another tree."""
    record = MemoryDigestRecord()
    digests = {"sushilog": "a1"}
    record.save(Path("one"), digests)
    digests["sushilog"] = "changed"
    assert (record.read(Path("one")), record.read(Path("two"))) == ({"sushilog": "a1"}, None)
