# test_collector.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests a collection over scripted programs, the ones that die included."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.collect.collector import CollectOptions, Collector
from sushicore.hardware_report.collect.program_launcher import ProgramExit
from sushicore.hardware_report.collect.redactor import Redactor
from sushicore.hardware_report.errors import SuiteError
from sushicore.hardware_report.record.model import ProgramEnd, RowName

from .scripted_programs import (
    K_MEASURED, K_PEAK, FixedProbe, ScriptedLauncher, acme_suite, device_line,
)

pytestmark = pytest.mark.medium

K_DONE = ProgramExit(0, 1.0)
K_BROKEN = {"kind": "error", "message": "ada broke it"}
K_BEGIN = {"kind": "begin", "operation": "Gemm", "dtype": "FLOAT32", "size": 64}


def _scripts(*devices: dict) -> dict:
    """Returns the scripts of a machine with *devices* where every program finishes."""
    return {
        "probe list": (devices, K_DONE),
        "probe before": ((K_PEAK,), K_DONE),
        "probe after": ((K_PEAK,), K_DONE),
        "level1": ((K_MEASURED, {"kind": "end"}), K_DONE),
        "gemm": ((K_MEASURED, {"kind": "end"}), K_DONE),
    }


def _collect(tmp_path, scripts: dict, options: CollectOptions = CollectOptions(), save=lambda r: None):
    """Runs a collection and returns its report and the launcher."""
    launcher = ScriptedLauncher(scripts)
    collector = Collector(
        acme_suite(tmp_path), launcher=launcher, probe=FixedProbe(),
        redactor=Redactor({"ada": "<user>"}), folder=tmp_path, created="now",
        say=lambda line: None, save=save)
    return collector.collect(options), launcher


def test_every_program_runs_on_every_device(tmp_path):
    """Pins each run to its device, and measures the device before and after its programs."""
    _, launcher = _collect(tmp_path, _scripts(device_line(0, "Alpha"), device_line(1, "Beta")))
    per_device = ["probe before", "level1", "gemm", "probe after"]
    assert launcher.runs == [("probe list", ""), *((name, "x:0") for name in per_device),
                             *((name, "x:1") for name in per_device)]


def test_a_crash_costs_its_own_program_alone(tmp_path):
    """Keeps the rows before the crash, names the row it struck at and runs the next program."""
    scripts = _scripts(device_line(0, "Alpha"))
    scripts["level1"] = ((K_MEASURED, K_BEGIN), ProgramExit(-11, 2.0, last_lines=("ada was here",)))
    report, _ = _collect(tmp_path, scripts)
    dead, alive = report.devices[0].programs
    assert (dead.end, len(dead.measurements)) == (ProgramEnd.CRASHED, 1)
    assert dead.unfinished == RowName("Gemm", "FLOAT32", 64)
    assert dead.last_lines == ("<user> was here",)
    assert alive.end is ProgramEnd.FINISHED


def test_the_reason_of_a_skipped_row_and_the_facts_of_a_device_name_nobody(tmp_path):
    """Hides a private text a program wrote as data, and keeps a number as it is."""
    facts = {"driver": "refused: /home/ada/x.so", "paths": ["/home/ada", 3], "memory": 12}
    scripts = _scripts({**device_line(0, "Alpha"), "facts": facts})
    scripts["level1"] = (({"kind": "skip", "operation": "Gemm", "dtype": "FLOAT64",
                           "reason": "ada has no aspect"}, {"kind": "end"}), K_DONE)
    report, _ = _collect(tmp_path, scripts)
    measured = report.devices[0]
    assert [skip.reason for skip in measured.programs[0].skips] == ["<user> has no aspect"]
    assert dict(measured.device.facts) == {
        "driver": "refused: /home/<user>/x.so", "paths": ("/home/<user>", 3), "memory": 12}


def test_a_problem_names_no_person_through_the_name_of_a_device(tmp_path):
    """Hides a private text in the device name a problem line starts with or holds."""
    scripts = _scripts(device_line(0, "ada card"), device_line(1, "ada card"))
    scripts["probe before"] = ((K_PEAK, K_BROKEN, {"kind": "end"}), K_DONE)
    report, _ = _collect(tmp_path, scripts)
    assert len(report.problems) == 2
    assert not any("ada" in problem for problem in report.problems)


def test_a_property_a_program_saw_is_kept_with_it(tmp_path):
    """Keeps it apart from what the device program measured."""
    scripts = _scripts(device_line(0, "Alpha"))
    scripts["level1"] = ((K_MEASURED, K_PEAK, {"kind": "end"}), K_DONE)
    report, _ = _collect(tmp_path, scripts)
    assert [seen.name for seen in report.devices[0].programs[0].characteristics] == ["compute"]


@pytest.mark.parametrize(("lines", "ended", "end"), [
    ((K_MEASURED, {"kind": "end"}), ProgramExit(-6, 1.0), ProgramEnd.FAULT_AT_EXIT),
    ((K_MEASURED, {"kind": "end"}), ProgramExit(None, 9.0, "stopped after 9 s"), ProgramEnd.FAULT_AT_EXIT),
    ((K_MEASURED, K_BROKEN, {"kind": "end"}), ProgramExit(-6, 1.0), ProgramEnd.FAILED),
    ((K_MEASURED,), ProgramExit(-6, 1.0), ProgramEnd.CRASHED),
])
def test_a_death_after_the_last_row_is_told_from_one_that_cost_rows(tmp_path, lines, ended, end):
    """Trusts the end line for the rows, and still counts an error the program told."""
    scripts = _scripts(device_line(0, "Alpha"))
    scripts["level1"] = (lines, ended)
    report, _ = _collect(tmp_path, scripts)
    assert report.devices[0].programs[0].end is end


@pytest.mark.parametrize(("lines", "ended", "problems"), [
    ((K_PEAK,), ProgramExit(-11, 1.0), ("Alpha: its measurement crashed: the signal SIGSEGV ended it",)),
    ((K_PEAK, K_BROKEN, {"kind": "end"}), K_DONE, ("Alpha: <user> broke it",)),
    ((K_PEAK,), ProgramExit(None, 9.0, "stopped after 9 s"),
     ("Alpha: its measurement timed out: stopped after 9 s",)),
    ((K_PEAK, {"kind": "end"}), ProgramExit(-6, 1.0), ()),
])
def test_a_property_that_was_lost_is_written_down(tmp_path, lines, ended, problems):
    """Says why a device has fewer properties, and is silent when all of them are there."""
    scripts = _scripts(device_line(0, "Alpha"))
    scripts["probe before"] = (lines, ended)
    report, _ = _collect(tmp_path, scripts)
    assert (report.problems, len(report.devices[0].before)) == (problems, 1)


def test_a_program_at_its_limit_is_told_from_one_that_never_started(tmp_path):
    """Records the two ends that leave no exit code."""
    scripts = _scripts(device_line(0, "Alpha"))
    scripts["level1"] = ((), ProgramExit(None, 9.0, "stopped after 9 s without a new result"))
    scripts["gemm"] = ((), ProgramExit(None, 0.0))
    report, _ = _collect(tmp_path, scripts)
    assert [(run.end, run.errors) for run in report.devices[0].programs] == [
        (ProgramEnd.TIMED_OUT, ("stopped after 9 s without a new result",)),
        (ProgramEnd.NOT_STARTED, ())]


def test_the_stream_of_one_program_is_not_read_for_the_next(tmp_path):
    """Leaves a program that wrote nothing without the rows of the one before it."""
    scripts = _scripts(device_line(0, "Alpha"))
    scripts["gemm"] = ((), ProgramExit(1, 1.0))
    report, _ = _collect(tmp_path, scripts)
    assert [len(run.measurements) for run in report.devices[0].programs] == [1, 0]


def test_the_report_is_saved_after_every_program(tmp_path):
    """Hands over a report that grows, so an interruption loses one program."""
    counts = []
    _collect(tmp_path, _scripts(device_line(0, "Alpha")),
             save=lambda report: counts.append(len(report.devices[0].programs)))
    assert counts == [0, 1, 2, 2]


def test_a_second_entry_of_one_device_is_left_out(tmp_path):
    """Measures a card two backends list once, and says so."""
    report, _ = _collect(tmp_path, _scripts(device_line(0, "Alpha"), device_line(1, "Alpha")))
    assert len(report.devices) == 1
    assert "device 1 was left out" in report.problems[0]


def test_a_selection_runs_only_what_it_names(tmp_path):
    """Runs one program on one device."""
    _, launcher = _collect(tmp_path, _scripts(device_line(0, "Alpha"), device_line(1, "Beta")),
                           CollectOptions(programs=("gemm",), devices=(1,)))
    assert launcher.runs[1:] == [("probe before", "x:1"), ("gemm", "x:1"), ("probe after", "x:1")]


def test_a_device_the_selection_leaves_out_is_named(tmp_path):
    """Lets a reader tell a device nobody asked for from one the programs cannot see."""
    report, _ = _collect(tmp_path, _scripts(device_line(0, "Alpha"), device_line(1, "Beta")),
                         CollectOptions(devices=(1,)))
    assert [device.name for device in report.unselected] == ["Alpha"]


@pytest.mark.parametrize(("options", "message"), [
    (CollectOptions(programs=("conv",)), "no program 'conv'; the programs are level1, gemm"),
    (CollectOptions(devices=(7,)), "no device 7"),
])
def test_a_selection_of_nothing_is_refused(tmp_path, options, message):
    """Raises before any benchmark runs."""
    with pytest.raises(SuiteError, match=message):
        _collect(tmp_path, _scripts(device_line(0, "Alpha")), options)


def test_a_machine_without_a_device_says_why(tmp_path):
    """Raises with what the exit code of the device program means."""
    scripts = {"probe list": ((), ProgramExit(0xC0000135, 0.1))}
    with pytest.raises(SuiteError, match="a library it needs"):
        _collect(tmp_path, scripts)
