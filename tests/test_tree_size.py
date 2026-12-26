# test_tree_size.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the size of a folder and how a person reads it."""

from __future__ import annotations

import pytest

from sushicore.tree_size import size_text, tree_size


@pytest.mark.medium
def test_the_size_counts_the_files_of_every_folder_below_the_tree(tmp_path):
    """Adds a file of the tree itself to one two folders down."""
    (tmp_path / "x" / "y").mkdir(parents=True)
    (tmp_path / "x" / "y" / "a.bin").write_bytes(b"1" * 10)
    (tmp_path / "b.bin").write_bytes(b"2" * 5)

    assert tree_size(tmp_path) == 15


@pytest.mark.medium
def test_a_folder_that_is_not_there_holds_nothing(tmp_path):
    """Another program may delete it while it is measured."""
    assert tree_size(tmp_path / "gone") == 0


@pytest.mark.small
@pytest.mark.parametrize(("size", "text"), [
    (512, "512 B"), (1536, "1.5 KiB"), (8 << 30, "8.0 GiB"), (3 << 40, "3.0 TiB"),
])
def test_a_size_is_written_in_the_largest_unit_that_fits(size, text):
    """Checks one size of each kind."""
    assert size_text(size) == text
