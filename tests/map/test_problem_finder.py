# test_problem_finder.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests how the rules are chosen and what they find is kept."""

from __future__ import annotations

import pytest

from sushicore.map.errors import UnknownRuleError
from sushicore.map.evidence import Evidence
from sushicore.map.finding import Finding, RuleCard, Severity
from sushicore.map.problem_finder import (
    K_RULES,
    chosen_rules,
    find_problems,
    gate_rules,
    has_violation,
)

from .sample_repository import evidence_of


pytestmark = pytest.mark.small


class _FixedRule:
    """Finds the same things in every repository."""

    card = RuleCard("fixed", Severity.ADVICE, "Fixed", "why", "do")

    def __init__(self, *found: tuple[str, float]) -> None:
        """Keeps the module and the weight of each thing it finds."""
        self._found = found

    def find(self, evidence: Evidence) -> list[Finding]:
        """Returns what the rule was made with."""
        return [
            Finding(self.card, (module,), module, weight=weight) for module, weight in self._found
        ]


def test_find_problems_puts_the_heaviest_first_and_leaves_vendored_code_out():
    """Orders by weight and drops a module below a vendored folder."""
    rule = _FixedRule(("a", 1), ("third_party/zip", 9), ("b", 2))
    assert [finding.message for finding in find_problems(evidence_of(), [rule])] == ["b", "a"]


def test_the_sample_has_one_violation():
    """Finds the link of audio that nothing includes."""
    found = find_problems(evidence_of())
    assert has_violation(found)
    assert [f.message for f in found if f.card.name == "unused-dependency"] == ["audio -> core"]


def test_has_violation_ignores_advice():
    """Passes a repository that only has advice."""
    assert not has_violation(find_problems(evidence_of(), [_FixedRule(("a", 1))]))


def test_chosen_rules_keeps_the_named_ones():
    """Returns one rule for its name and every rule for no name."""
    assert [rule.card.name for rule in chosen_rules(["hub-module"])] == ["hub-module"]
    assert chosen_rules([]) == K_RULES


def test_chosen_rules_refuses_an_unknown_name():
    """Names the rules there are when one does not exist."""
    with pytest.raises(UnknownRuleError, match="no rule is called `nope`.*hub-module"):
        chosen_rules(["nope"])


def test_rule_names_are_unique():
    """Gives each rule a name of its own, since a finding is filed under it."""
    names = [rule.card.name for rule in K_RULES]
    assert len(set(names)) == len(names)


def test_gate_rules_are_the_ones_the_source_lines_prove():
    """Keeps out of the gate every rule that also depends on how the CMake files are read."""
    assert [rule.card.name for rule in gate_rules()] == [
        "module-cycle", "private-reach", "header-cycle"
    ]
