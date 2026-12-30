# test_former_tree_name.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the names build trees had, by which the ones on a disk are found."""

from __future__ import annotations

import pytest

from sushicore.former_tree_name import read_former_folder

pytestmark = pytest.mark.small


@pytest.mark.parametrize("folder, read", [
    ("default-debug", ("", "debug")),
    ("asan-release", ("asan", "release")),
    ("native-relwithdebinfo", ("native", "relwithdebinfo")),
    ("sushisycl-debug", ("", "debug")),
])
def test_a_former_folder_is_read_as_its_word_and_its_build_type(folder, read):
    assert read_former_folder(folder) == read
