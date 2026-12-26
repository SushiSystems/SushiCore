# test_session.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the file a collection leaves."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from sushicore.hardware_report.collect import session
from sushicore.hardware_report.collect.collector import CollectOptions
from sushicore.hardware_report.collect.program_launcher import ProgramExit
from sushicore.hardware_report.record.report_file import read_report

from .scripted_programs import K_MEASURED, FixedProbe, ScriptedLauncher, acme_suite, device_line

pytestmark = pytest.mark.medium

K_NOW = datetime(2026, 1, 2, 3, 4, tzinfo=timezone.utc)


def _collect(tmp_path, monkeypatch, label: str = "", gemm=ProgramExit(0, 1.0)):
    """Collects into the folder `out` over scripted programs."""
    monkeypatch.setattr(session, "quiet_crash_windows", lambda: None)
    launcher = ScriptedLauncher({"probe list": ((device_line(0, "Alpha (TM) 9"),), ProgramExit(0, 1.0)),
                                 "gemm": ((K_MEASURED,), gemm)})
    return session.collect_to_file(acme_suite(tmp_path), tmp_path / "out", CollectOptions(label),
                                   lambda line: None, launcher=launcher, probe=FixedProbe(), now=K_NOW)


def test_the_file_is_named_for_the_device_and_the_time(tmp_path, monkeypatch):
    """Leaves one finished file that reads back as a report."""
    path = _collect(tmp_path, monkeypatch)
    assert [entry.name for entry in (tmp_path / "out").iterdir()] == [path.name]
    assert path.name == "alpha_tm_9-20260102-0304.hwreport.json"
    assert read_report(path.read_text(encoding="utf-8")).created == "2026-01-02T03:04:00+00:00"


def test_a_label_names_the_file(tmp_path, monkeypatch):
    """Uses the label in place of the device's name."""
    assert _collect(tmp_path, monkeypatch, "My desk").name.startswith("my_desk-")
