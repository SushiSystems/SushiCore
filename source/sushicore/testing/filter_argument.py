# filter_argument.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Hands a GoogleTest filter to a test program, whatever its length."""

from __future__ import annotations

from pathlib import Path

from ..files import Files

#: The longest filter given on the command line; Windows starts no command over 32767 characters.
K_LONGEST_ON_THE_COMMAND_LINE = 16_000


def filter_argument(gtest_filter: str, flag_file: Path, files: Files) -> str:
    """Return the argument that makes a test program run the cases of *gtest_filter*.

    A filter over ``K_LONGEST_ON_THE_COMMAND_LINE`` is written to *flag_file*, and the argument
    names that file.
    """
    flag = f"--gtest_filter={gtest_filter}"
    if len(gtest_filter) <= K_LONGEST_ON_THE_COMMAND_LINE:
        return flag
    files.write_text(flag_file, flag + "\n")
    return f"--gtest_flagfile={flag_file}"
