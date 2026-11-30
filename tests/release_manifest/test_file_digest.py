# test_file_digest.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the record of one file of a release."""

import pytest

from sushicore.release_manifest.file_digest import FileDigest

pytestmark = pytest.mark.small


def test_two_records_of_the_same_file_are_equal_and_a_changed_size_is_not():
    assert FileDigest("bin/a", "ab" * 32, 3) == FileDigest("bin/a", "ab" * 32, 3)
    assert FileDigest("bin/a", "ab" * 32, 3) != FileDigest("bin/a", "ab" * 32, 4)
