# test_suite.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that a suite survives the way to its file and back."""

from __future__ import annotations

import dataclasses
import os
from pathlib import Path, PurePosixPath

import pytest

from sushicore.hardware_report.collect.suite import (
    BenchSuite, DeviceProgram, SuiteProgram, suite_from_json, suite_to_json,
    with_libraries,
)
from sushicore.hardware_report.errors import SuiteError
from sushicore.hardware_report.record.model import SuiteIdentity

pytestmark = pytest.mark.small

K_SUITE = BenchSuite(
    SuiteIdentity("acme", "1.0.0", "abc"), Path("kit"),
    DeviceProgram(PurePosixPath("bin/probe"), ("--list",), ("--full",), ("--short",)),
    (SuiteProgram("gemm", PurePosixPath("bin/benchmark_gemm"), ("64",)),), {})
K_VARIABLE = "PATH" if os.name == "nt" else "LD_LIBRARY_PATH"


def test_a_suite_comes_back_as_it_was():
    """Reads what was written, with its libraries first in the search path."""
    read = suite_from_json(suite_to_json(K_SUITE, "bin"), Path("kit"), {K_VARIABLE: "old"})
    assert dataclasses.replace(read, environment={}) == K_SUITE
    assert read.environment[K_VARIABLE] == os.pathsep.join((str(Path("kit/bin")), "old"))


def test_an_empty_search_path_gains_the_folder_alone():
    """Adds no separator, which Linux would read as the working directory."""
    assert with_libraries({}, Path("bin"))[K_VARIABLE] == "bin"


@pytest.mark.parametrize(("text", "message"), [
    ("{", "not JSON"), ("{}", "not a suite file"),
    ('{"format": "sushi.bench_suite", "format_version": 7}', "version 7"),
])
def test_another_file_is_refused(text, message):
    """Raises with what is wrong."""
    with pytest.raises(SuiteError, match=message):
        suite_from_json(text, Path("kit"), {})
