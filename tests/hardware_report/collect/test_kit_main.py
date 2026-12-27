# test_kit_main.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the command a person runs in an unpacked kit."""

from __future__ import annotations

import os

import pytest

from sushicore.hardware_report.collect import kit_main
from sushicore.hardware_report.collect.run_limits import RunLimits
from sushicore.hardware_report.collect.suite import suite_to_json

from .scripted_programs import acme_suite

pytestmark = pytest.mark.medium


@pytest.fixture
def kit(tmp_path):
    """Returns a folder with a suite file."""
    (tmp_path / "suite.json").write_text(suite_to_json(acme_suite(tmp_path), "bin"), encoding="utf-8")
    return tmp_path


def test_the_file_to_send_back_is_named(kit, monkeypatch, capsys):
    """Runs the suite with the options given and prints the path of the report."""
    asked = []

    def collect(suite, folder, options, say):
        """Records what was asked and returns a file."""
        asked.append((suite.identity.project, folder, options.programs, options.devices,
                      options.limits))
        return folder / "a.hwreport.json"

    monkeypatch.setattr(kit_main, "collect_to_file", collect)
    assert kit_main.main(kit, ["--only", "gemm", "--device", "1", "--silence", "2"]) == 0
    assert asked == [("acme", kit, ("gemm",), (1,), RunLimits(silence=2.0))]
    assert str(kit / "a.hwreport.json") in capsys.readouterr().out


def test_a_folder_without_a_suite_says_so(tmp_path, capsys):
    """Ends with status 1 and a line, not a traceback."""
    assert kit_main.main(tmp_path, []) == 1
    assert "could not be made" in capsys.readouterr().out


def test_a_stopped_collection_says_what_is_left(kit, monkeypatch, capsys):
    """Ends with the code of an interrupted program."""

    def stop(*_):
        """Interrupts as Ctrl-C does."""
        raise KeyboardInterrupt

    monkeypatch.setattr(kit_main, "collect_to_file", stop)
    assert kit_main.main(kit, []) == 130
    assert "every program that had finished" in capsys.readouterr().out


@pytest.mark.skipif(os.name == "nt", reason="Windows has no executable mark")
def test_a_program_unpacked_without_its_mark_can_run(kit, monkeypatch):
    """Marks the programs, since Python's own unpacker writes them as plain files."""
    program = kit / "gemm"
    program.write_text("")
    program.chmod(0o644)
    monkeypatch.setattr(kit_main, "collect_to_file", lambda *_: kit / "a.hwreport.json")

    kit_main.main(kit, [])

    assert os.access(program, os.X_OK)
