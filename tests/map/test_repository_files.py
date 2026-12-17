# test_repository_files.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests how the files of a working tree are listed and read."""

from __future__ import annotations

import pytest

from sushicore.map.repository_files import DiskRepositoryFiles


pytestmark = pytest.mark.medium


def test_paths_of_a_folder_without_git_leave_out_build_output(tmp_path, monkeypatch):
    """Walks a plain folder and skips the folders a build fills."""
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    for relative in ("modules/core/id.hpp", "build/generated.hpp", "README.md"):
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x", encoding="utf-8")
    assert DiskRepositoryFiles(tmp_path).paths() == ["README.md", "modules/core/id.hpp"]


def test_read_replaces_bytes_that_are_not_utf8(tmp_path):
    """Returns text for a file with a stray byte instead of failing."""
    (tmp_path / "bad.hpp").write_bytes(b"a\xffb")
    assert DiskRepositoryFiles(tmp_path).read("bad.hpp") == "a\ufffdb"
