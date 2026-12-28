# test_problem_report.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the text and the data the findings are written as."""

from __future__ import annotations

import json

import pytest

from sushicore.map.accepted_findings import Acceptance, SortedFindings
from sushicore.map.finding import Finding
from sushicore.map.model import Location
from sushicore.map.problem_report import K_SHOWN, about_module, report_lines, report_payload
from sushicore.map.rules.unused_module import UnusedModuleRule


pytestmark = pytest.mark.small


K_RULE = UnusedModuleRule()


def _finding(name: str, lines: int = 1) -> Finding:
    """Returns a finding about the module *name* shown by a number of *lines*."""
    return Finding(
        K_RULE.card, (name,), name, tuple(Location("f.hpp", i + 1) for i in range(lines))
    )


def _open(*findings: Finding) -> SortedFindings:
    """Returns *findings* with none of them accepted."""
    return SortedFindings(tuple(findings))


def _decided() -> SortedFindings:
    """Returns one accepted finding about `a` and one acceptance about `b` that is stale."""
    return SortedFindings(
        (), ((_finding("a"), "a plugin loads it"),),
        (Acceptance("unused-module", frozenset({"b"}), "gone"),),
    )


def test_report_lines_puts_a_single_line_beside_its_finding_and_ends_with_the_remedy():
    """Writes the severity, the count, the finding with its place, the reason and the remedy."""
    lines = list(report_lines([K_RULE], _open(_finding("a")), every=False))
    assert lines == ["waste", f"  {K_RULE.card.title}: 1  [unused-module]", "    a  f.hpp:1",
                     f"    why: {K_RULE.card.why}", f"    do:  {K_RULE.card.remedy}"]


def test_report_lines_says_what_it_left_out():
    """Counts the findings and the lines beyond the limits."""
    many = _open(*[_finding("a", 5)] * (K_SHOWN + 2))
    text = "\n".join(report_lines([K_RULE], many, every=False))
    assert "... 2 more; --all prints them" in text and "... 2 more lines" in text


def test_report_lines_leaves_nothing_out_when_all_is_asked_for():
    """Writes every finding and every line."""
    many = _open(*[_finding("a", 5)] * (K_SHOWN + 2))
    lines = list(report_lines([K_RULE], many, every=True))
    assert lines.count("      f.hpp:5") == K_SHOWN + 2


def test_report_payload_is_plain_data_that_names_the_rule():
    """Survives JSON and files each finding under the name of its rule."""
    payload = json.loads(json.dumps(report_payload("sample", [K_RULE], _open(_finding("a")))))
    assert payload["rules"][0]["remedy"] == K_RULE.card.remedy
    assert payload["findings"] == [
        {"rule": "unused-module", "modules": ["a"], "names": ["a"], "message": "a",
         "where": ["f.hpp:1"]}
    ]


def test_report_lines_lists_what_is_accepted_with_its_reason_and_what_is_stale():
    """Counts no accepted finding under its rule and writes both lists at the end."""
    assert list(report_lines([K_RULE], _decided(), every=False))[1:] == [
        f"  {K_RULE.card.title}: 0  [unused-module]",
        "accepted: 1", "  [unused-module] a", "    because: a plugin loads it",
        "accepted, but found no more: 1", "  unused-module b",
    ]


def test_report_payload_keeps_accepted_and_stale_apart_from_the_open_findings():
    """Gives an agent the reason of each accepted finding and the names of each stale entry."""
    payload = report_payload("sample", [K_RULE], _decided())
    assert payload["findings"] == []
    assert [(one["message"], one["reason"]) for one in payload["accepted"]] == [
        ("a", "a plugin loads it")
    ]
    assert payload["stale_acceptances"] == [{"rule": "unused-module", "names": ["b"]}]


def test_about_module_keeps_what_names_the_module():
    """Drops the open, accepted and stale entries about other modules, and none for no module."""
    assert about_module(_decided(), "b") == SortedFindings((), (), _decided().stale)
    assert about_module(_decided(), "") == _decided()
