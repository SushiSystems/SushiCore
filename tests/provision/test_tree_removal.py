# test_tree_removal.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for deleting a directory tree."""

from __future__ import annotations

import os
import stat

import pytest

from sushicore.provision import tree_removal


@pytest.mark.medium
def test_remove_tree_deletes_a_tree_with_a_read_only_file(tmp_path):
    """Check that a read-only file does not stop the removal of its folder."""
    folder = tmp_path / "tree"
    folder.mkdir()
    locked = folder / "locked.txt"
    locked.write_text("x", encoding="utf-8")
    os.chmod(locked, stat.S_IREAD)
    tree_removal.remove_tree(folder)
    assert not folder.exists()


@pytest.mark.medium
def test_discard_tree_reports_a_deletion_the_system_refuses(tmp_path, monkeypatch):
    """Check that a refused deletion is reported as False and not raised."""
    def refuse(path):
        """Fail as the system does on a file another process holds open."""
        raise PermissionError(f"in use: {path}")

    monkeypatch.setattr(tree_removal, "remove_tree", refuse)
    assert tree_removal.discard_tree(tmp_path) is False
