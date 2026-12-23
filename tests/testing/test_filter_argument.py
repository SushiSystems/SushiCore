# test_filter_argument.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests handing a GoogleTest filter to a test program."""

from pathlib import Path

import pytest

from sushicore.files_memory import MemoryFiles
from sushicore.testing.filter_argument import K_LONGEST_ON_THE_COMMAND_LINE, filter_argument

pytestmark = pytest.mark.small

K_FLAG_FILE = Path("/repo/build/test_results/gtest/core.small_shard_0of1.flags")


def test_a_short_filter_is_the_argument_itself_and_writes_no_file():
    files = MemoryFiles({})
    assert filter_argument("Small_A.*", K_FLAG_FILE, files) == "--gtest_filter=Small_A.*"
    assert not files.is_file(K_FLAG_FILE)


def test_a_filter_over_the_limit_is_written_to_the_file_the_argument_names():
    files = MemoryFiles({})
    long_filter = "A" * (K_LONGEST_ON_THE_COMMAND_LINE + 1)
    assert filter_argument(long_filter, K_FLAG_FILE, files) == f"--gtest_flagfile={K_FLAG_FILE}"
    assert files.read_text(K_FLAG_FILE) == f"--gtest_filter={long_filter}\n"
