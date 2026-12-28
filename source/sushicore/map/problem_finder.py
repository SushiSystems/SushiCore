# problem_finder.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Runs every rule over a dependency map and orders what they find."""

from __future__ import annotations

from collections.abc import Sequence

from sushicore.vendored_paths import is_vendored_path

from .errors import UnknownRuleError
from .evidence import Evidence
from .finding import Finding, FindingRule, Severity
from .rules.busy_base import BusyBaseRule
from .rules.cheap_cut import CheapCutRule
from .rules.header_cycle import HeaderCycleRule
from .rules.hidden_coupling import HiddenCouplingRule
from .rules.hub_module import HubModuleRule
from .rules.module_cycle import ModuleCycleRule
from .rules.private_reach import PrivateReachRule
from .rules.test_only_header import TestOnlyHeaderRule
from .rules.undeclared_dependency import UndeclaredDependencyRule
from .rules.unused_dependency import UnusedDependencyRule
from .rules.unused_module import UnusedModuleRule
from .rules.upward_dependency import UpwardDependencyRule

#: Stands for a file of a module, since the vendored check reads the folders above a file.
K_ANY_FILE = "CMakeLists.txt"
#: Every rule in the order it is shown.
K_RULES: tuple[FindingRule, ...] = (
    ModuleCycleRule(), UpwardDependencyRule(), PrivateReachRule(), HeaderCycleRule(),
    UndeclaredDependencyRule(), UnusedDependencyRule(), UnusedModuleRule(), TestOnlyHeaderRule(),
    CheapCutRule(), HubModuleRule(), BusyBaseRule(), HiddenCouplingRule(),
)


def chosen_rules(names: Sequence[str]) -> tuple[FindingRule, ...]:
    """Returns the rules called *names*, or every rule when no name is given.

    Raises:
        UnknownRuleError: When a name belongs to no rule; the message lists the names there are.
    """
    known = {rule.card.name for rule in K_RULES}
    for name in names:
        if name not in known:
            raise UnknownRuleError(
                f"no rule is called `{name}`. Rules: {', '.join(sorted(known))}."
            )
    return tuple(rule for rule in K_RULES if not names or rule.card.name in names)


def find_problems(evidence: Evidence, rules: Sequence[FindingRule] = K_RULES) -> list[Finding]:
    """Returns what *rules* find outside vendored code, rule by rule and the heaviest first."""
    found: list[Finding] = []
    for rule in rules:
        kept = [
            f for f in rule.find(evidence) if not is_vendored_path(f"{f.modules[0]}/{K_ANY_FILE}")
        ]
        found.extend(sorted(kept, key=lambda finding: -finding.weight))
    return found


def gate_rules() -> tuple[FindingRule, ...]:
    """Returns the rules whose findings the source lines alone prove."""
    return tuple(rule for rule in K_RULES if rule.card.is_gate)


def has_violation(findings: Sequence[Finding]) -> bool:
    """Returns whether one of *findings* breaks the structure the repository declares."""
    return any(finding.card.severity is Severity.VIOLATION for finding in findings)
