# test_kit_builder.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that a kit holds what it needs and runs on Python alone."""

from __future__ import annotations

import dataclasses
import json
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

import pytest

from sushicore.hardware_report.collect.suite import BenchSuite, DeviceProgram, SuiteProgram
from sushicore.hardware_report.errors import KitError
from sushicore.hardware_report.kit.kit_builder import KitBuilder
from sushicore.hardware_report.record.model import SuiteIdentity

pytestmark = pytest.mark.medium


class _FixedFinder:
    """Finds the same libraries for every program."""

    def __init__(self, *libraries: Path) -> None:
        """Keeps the libraries."""
        self._libraries = list(libraries)

    def find(self, programs, environment) -> list[Path]:
        """Returns the libraries."""
        return self._libraries


@pytest.fixture
def suite(tmp_path) -> BenchSuite:
    """Writes two programs and two libraries, and returns the suite of the programs."""
    for name in ("tests/probe", "tests/benchmark_gemm", "lib/core.so", "lib/adapter.so", "LICENSE"):
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_bytes(name.encode())
    return BenchSuite(
        SuiteIdentity("acme", "1.0.0"), tmp_path,
        DeviceProgram(PurePosixPath("tests/probe"), ("--list",), (), ()),
        (SuiteProgram("gemm", PurePosixPath("tests/benchmark_gemm")),), {})


def _build(suite: BenchSuite) -> Path:
    """Builds the kit and returns the folder it unpacks to."""
    root = suite.root
    builder = KitBuilder(suite, [root / "lib/adapter.so"], {"licenses/acme.txt": root / "LICENSE"},
                         _FixedFinder(root / "lib/core.so"))
    with zipfile.ZipFile(builder.build(root / "acme-kit.zip")) as kit:
        kit.extractall(root / "unpacked")
    return root / "unpacked" / "acme-kit"


def test_the_programs_and_their_libraries_share_a_folder(suite):
    """Puts the libraries where a program looks first, and points the suite at them."""
    kit = _build(suite)
    assert sorted(path.name for path in (kit / "bin").iterdir()) == [
        "adapter.so", "benchmark_gemm", "core.so", "probe"]
    described = json.loads((kit / "suite.json").read_text(encoding="utf-8"))
    assert described["programs"][0]["path"] == "bin/benchmark_gemm"
    assert described["library_folder"] == "bin"


def test_a_licence_file_is_where_it_was_asked_for(suite):
    """Carries the terms of the programs beside them."""
    assert (_build(suite) / "licenses" / "acme.txt").read_bytes() == b"LICENSE"


def test_a_kit_starts_with_the_standard_library_alone(suite):
    """Runs the start script in a Python that sees no installed package."""
    done = subprocess.run([sys.executable, "-I", "-S", str(_build(suite) / "collect.py"), "--help"],
                          capture_output=True, text=True, timeout=9)
    assert done.returncode == 0, done.stderr
    assert "Nothing is sent anywhere" in " ".join(done.stdout.split())


def test_a_program_that_is_not_built_is_named(suite):
    """Raises before anything is written."""
    absent = dataclasses.replace(suite, programs=(SuiteProgram("fft", PurePosixPath("tests/fft")),))
    with pytest.raises(KitError, match="fft is not built"):
        KitBuilder(absent, finder=_FixedFinder()).build(suite.root / "kit.zip")
    assert not (suite.root / "kit.zip").exists()
