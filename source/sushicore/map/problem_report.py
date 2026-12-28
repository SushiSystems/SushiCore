# problem_report.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Writes the findings of a dependency map as text for a terminal and as data for an agent."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from typing import Any

from .accepted_findings import SortedFindings
from .finding import Finding, FindingRule, Severity


K_SHOWN = 20
K_SHOWN_LINES = 3


def about_module(findings: SortedFindings, directory: str) -> SortedFindings:
    """Returns those of *findings* that name the module at *directory*, or all for an empty one."""
    if not directory:
        return findings
    return SortedFindings(
        standing=tuple(one for one in findings.standing if directory in one.modules),
        accepted=tuple(pair for pair in findings.accepted if directory in pair[0].modules),
        stale=tuple(one for one in findings.stale if directory in one.names),
    )


def report_lines(
    rules: Sequence[FindingRule], findings: SortedFindings, *, every: bool
) -> Iterator[str]:
    """Yields the text report: each rule with its count, its findings and what to do about them.

    *every* lifts the limit on the findings of one rule and on the lines of one finding.
    """
    severity: Severity | None = None
    for rule in rules:
        card = rule.card
        if card.severity is not severity:
            severity = card.severity
            yield f"{severity.value}"
        found = [finding for finding in findings.standing if finding.card is card]
        yield f"  {card.title}: {len(found)}  [{card.name}]"
        visible = found if every else found[:K_SHOWN]
        for finding in visible:
            yield from _finding_lines(finding, every=every)
        if len(visible) < len(found):
            yield f"    ... {len(found) - len(visible)} more; --all prints them"
        if found:
            yield f"    why: {card.why}"
            yield f"    do:  {card.remedy}"
    if findings.accepted:
        yield f"accepted: {len(findings.accepted)}"
        for finding, reason in findings.accepted:
            yield f"  [{finding.card.name}] {finding.message}"
            yield f"    because: {reason}"
    if findings.stale:
        yield f"accepted, but found no more: {len(findings.stale)}"
        for entry in findings.stale:
            yield f"  {entry.label()}"


def report_payload(
    name: str, rules: Sequence[FindingRule], findings: SortedFindings
) -> dict[str, Any]:
    """Returns the report of the repository *name* as plain data, without a limit."""
    return {
        "repository": name,
        "rules": [rule_payload(rule) for rule in rules],
        "findings": [finding_payload(finding) for finding in findings.standing],
        "accepted": [
            {**finding_payload(finding), "reason": reason} for finding, reason in findings.accepted
        ],
        "stale_acceptances": [
            {"rule": one.rule, "names": sorted(one.names)} for one in findings.stale
        ],
    }


def rule_payload(rule: FindingRule) -> dict[str, Any]:
    """Returns the card of *rule* as plain data."""
    card = rule.card
    return {
        "name": card.name, "severity": card.severity.value, "title": card.title,
        "why": card.why, "remedy": card.remedy, "is_gate": card.is_gate,
    }


def finding_payload(finding: Finding) -> dict[str, Any]:
    """Returns *finding* as plain data; its rule is named and not repeated."""
    return {
        "rule": finding.card.name,
        "modules": list(finding.modules),
        "names": list(finding.names),
        "message": finding.message,
        "where": [str(location) for location in finding.where],
    }


def _finding_lines(finding: Finding, *, every: bool) -> Iterator[str]:
    """Yields the message of *finding*, with its line beside it when it has only one."""
    if len(finding.where) == 1:
        yield f"    {finding.message}  {finding.where[0]}"
        return
    yield f"    {finding.message}"
    shown = finding.where if every else finding.where[:K_SHOWN_LINES]
    for location in shown:
        yield f"      {location}"
    if len(shown) < len(finding.where):
        yield f"      ... {len(finding.where) - len(shown)} more lines"
