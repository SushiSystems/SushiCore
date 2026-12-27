# test_commands.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the `report` commands a Sushi command line mounts."""

from __future__ import annotations

from pathlib import Path, PurePosixPath

import pytest
from typer.testing import CliRunner

from sushicore.hardware_report import commands
from sushicore.hardware_report.collect.run_limits import RunLimits
from sushicore.hardware_report.collect.suite import BenchSuite, DeviceProgram
from sushicore.hardware_report.commands import create_report_app
from sushicore.hardware_report.errors import SuiteError
from sushicore.hardware_report.record.model import ProgramEnd, SuiteIdentity
from sushicore.hardware_report.record.report_file import write_report

from .sample_report import device, report, row, run

pytestmark = pytest.mark.medium


class _RecordingWindow:
    """Remembers the pages it was asked to show."""

    def __init__(self) -> None:
        """Starts with no pages."""
        self.pages: list[Path] = []

    def open(self, page: Path) -> None:
        """Records *page* and shows nothing."""
        self.pages.append(page)


class _Source:
    """States a suite with no programs in a folder of the test."""

    def __init__(self, folder: Path) -> None:
        """Keeps the folder."""
        self._folder = folder

    def suite(self, tree: str | None) -> BenchSuite:
        """Returns the suite, or raises for the tree named `missing`."""
        if tree == "missing":
            raise SuiteError("there is no tree missing")
        return BenchSuite(SuiteIdentity("acme", "1.0.0"), self._folder,
                          DeviceProgram(PurePosixPath("probe"), (), (), ()), (), {})

    def plugins(self) -> list[Path]:
        """Returns no library."""
        return []

    def notices(self) -> dict[str, Path]:
        """Returns no file."""
        return {}

    def folder(self) -> Path:
        """Returns the folder."""
        return self._folder


@pytest.fixture
def folder(tmp_path) -> Path:
    """Returns a folder with the report of a device where one program crashed."""
    sample = report(device(run(row()), run(program="gemm", end=ProgramEnd.CRASHED)))
    (tmp_path / "alpha.hwreport.json").write_text(write_report(sample), encoding="utf-8")
    return tmp_path


def _run(folder: Path, *arguments: str, window: _RecordingWindow | None = None) -> tuple[int, str]:
    """Runs the application and returns the exit code and the reported text."""
    lines: list[str] = []
    app = create_report_app(invocation="sx report", source=_Source(folder), report=lines.append,
                            window=window or _RecordingWindow())
    result = CliRunner().invoke(app, list(arguments))
    return result.exit_code, "\n".join(lines)


def test_show_reads_the_reports_of_the_projects_folder(folder):
    """Names the device and the crashed program with no path given."""
    code, text = _run(folder, "show")
    assert code == 0
    assert "Alpha" in text and "gemm: crashed" in text


def test_page_writes_the_page_and_opens_it(folder):
    """Hands the written file to the window."""
    window = _RecordingWindow()
    assert _run(folder, "page", window=window)[0] == 0
    assert window.pages == [folder / "hardware_report.html"]
    assert window.pages[0].is_file()


def test_page_with_no_open_opens_nothing(folder):
    """Writes the page and leaves the window alone."""
    window = _RecordingWindow()
    _run(folder, "page", "--no-open", window=window)
    assert window.pages == []


def test_export_writes_every_table(folder):
    """Leaves the four CSV files in the named folder."""
    assert _run(folder, "export", "--out", str(folder / "t"))[0] == 0
    assert sorted(path.name for path in (folder / "t").iterdir()) == [
        "characteristics.csv", "devices.csv", "findings.csv", "measurements.csv"]


def test_a_file_that_is_no_report_is_named(folder):
    """Ends with status 1 and a line that names the file."""
    wrong = folder / "wrong.json"
    wrong.write_text("{}", encoding="utf-8")
    code, text = _run(folder, "show", str(wrong))
    assert code == 1
    assert "wrong.json" in text


def test_collect_passes_the_options_on(folder, monkeypatch):
    """Hands the selection to the collection and names the file it wrote."""
    asked = []

    def collect(suite, out, options, say):
        """Records what was asked and returns a file."""
        asked.append((out, options.label, options.programs, options.devices, options.limits))
        return out / "x.hwreport.json"

    monkeypatch.setattr(commands, "collect_to_file", collect)
    code, text = _run(folder, "collect", "--label", "desk", "--only", "gemm", "--device", "1",
                      "--timeout", "5", "--silence", "2")
    assert (code, asked) == (0, [(folder, "desk", ("gemm",), (1,), RunLimits(5.0, 2.0))])
    assert "x.hwreport.json" in text


def test_collect_reports_a_missing_tree(folder):
    """Ends with status 1 and the message of the project."""
    assert _run(folder, "collect", "--build-dir", "missing") == (1, "there is no tree missing")


def test_without_a_source_only_report_files_are_read(folder):
    """Leaves out the commands that need built benchmarks."""
    app = create_report_app(invocation="x")
    assert CliRunner().invoke(app, ["collect"]).exit_code == 2
