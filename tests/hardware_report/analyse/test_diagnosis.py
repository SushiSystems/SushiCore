# test_diagnosis.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that every rule runs and that the worst finding leads."""

from __future__ import annotations

from importlib import resources

import pytest

from sushicore.hardware_report.analyse.diagnosis import K_RULES, diagnose
from sushicore.hardware_report.analyse.finding import Finding, Severity

from ..sample_report import fleet

pytestmark = pytest.mark.small


class _Fixed:
    """Finds the same things in every fleet."""

    def __init__(self, *findings: Finding) -> None:
        """Keeps what is found."""
        self._findings = findings

    def find(self, fleet):
        """Returns what is kept."""
        return self._findings


def _finding(severity: Severity, subject: str, weight: float) -> Finding:
    """Returns a finding named by its subject."""
    return Finding(severity, "rule", "Alpha", subject, "", weight)


def test_the_broken_lead_and_then_the_heaviest():
    """Orders across the rules."""
    rules = (_Fixed(_finding(Severity.SLOW, "light", 0.1), _finding(Severity.NOTE, "note", 0.9)),
             _Fixed(_finding(Severity.SLOW, "heavy", 0.8), _finding(Severity.BROKEN, "dead", 0.0)))
    assert [found.subject for found in diagnose(fleet(), rules)] == ["dead", "heavy", "light", "note"]


def test_every_file_of_rules_is_run():
    """Fails for a rule that was written and never listed."""
    folder = resources.files("sushicore.hardware_report.analyse.rules")
    files = {entry.name.removesuffix(".py") for entry in folder.iterdir()
             if entry.name.endswith(".py") and entry.name != "__init__.py"}
    assert {type(rule).__module__.rsplit(".", 1)[1] for rule in K_RULES} == files
