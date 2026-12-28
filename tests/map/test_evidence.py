# test_evidence.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what the rules read of a repository and its history."""

from __future__ import annotations

import pytest

from .sample_repository import evidence_of


pytestmark = pytest.mark.small


def test_changes_counts_a_commit_once_for_each_module():
    """Counts two files of one module in one commit as one change, and an unowned file as none."""
    both = frozenset({"modules/core/README.md", "modules/core/CMakeLists.txt"})
    evidence = evidence_of(commits=(both, frozenset({"CMakeLists.txt"})))
    assert evidence.changes == {"modules/core": 1}


@pytest.mark.parametrize(("path", "is_test"), [
    ("tests/core/test_id.cpp", True),
    ("modules/core/include/core/id.hpp", False),
    ("tests.cpp", False),
])
def test_is_test_file_reads_the_folders(path, is_test):
    """Takes a file for a test by a folder of tests above it, never by its own name."""
    assert evidence_of().is_test_file(path) is is_test


def test_highest_needs_the_least_count():
    """Returns nobody when even the most used module stays below the bar."""
    evidence = evidence_of()
    assert (evidence.highest(evidence.users, 3), evidence.highest(evidence.users, 4)) == (
        {"modules/core"}, set()
    )
