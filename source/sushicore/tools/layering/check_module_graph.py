# check_module_graph.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Checks a repository's dependency map for what its source lines prove wrong.

Usage: python -m sushicore.tools.layering.check_module_graph [repository root] [--report] [--rule NAME]
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

from sushicore.map.accepted_findings import K_ACCEPTED_PATH, AcceptedFindings, SortedFindings
from sushicore.map.dependency_analysis import DependencyAnalysis
from sushicore.map.errors import AcceptedFindingsError
from sushicore.map.evidence import Evidence
from sushicore.map.finding import Finding, FindingRule
from sushicore.map.map_builder import MapBuilder
from sushicore.map.problem_finder import K_RULES, find_problems, gate_rules
from sushicore.map.repository_files import DiskRepositoryFiles, RepositoryFiles
from sushicore.map.rules.private_reach import PrivateReachRule
from sushicore.tools.checking.checker import Checker, Issue, Rule, run
from sushicore.tools.layering.check_layering import reports_reach


@dataclass(frozen=True, slots=True)
class ModuleGraph:
    """Holds what the gate rules found in one repository, and what is wrong with its accepted list."""

    root: Path
    findings: SortedFindings
    list_error: str = ""


def judge(root: Path, files: RepositoryFiles) -> ModuleGraph:
    """Returns what the gate rules prove of the repository *files* holds, by certain includes alone.

    An accepted finding is gone only when the map with every include no longer shows it.
    """
    rules = gate_rules()
    names = {rule.card.name for rule in rules}
    repository = MapBuilder(files, root.name).build()
    proven = find_problems(Evidence(DependencyAnalysis(repository.proven())), rules)
    try:
        accepted = AcceptedFindings.of(files, {rule.card.name for rule in K_RULES})
    except AcceptedFindingsError as error:
        return ModuleGraph(root, SortedFindings(tuple(proven)), str(error))
    shown = find_problems(Evidence(DependencyAnalysis(repository)), rules)
    stale = accepted.sort(shown, names).stale
    decided = accepted.sort(proven, names)
    return ModuleGraph(root, replace(decided, standing=_unreported(decided.standing, files), stale=stale))


def _unreported(findings: Sequence[Finding], files: RepositoryFiles) -> tuple[Finding, ...]:
    """Returns *findings* without the private reaches whose every line the layering checker reports."""
    return tuple(
        finding for finding in findings
        if finding.card is not PrivateReachRule.card
        or not all(reports_reach(at.path, files.read(at.path), at.line) for at in finding.where)
    )


def collect(paths: Sequence[Path]) -> Iterable[ModuleGraph]:
    """Returns the judged graph of each given repository."""
    return [judge(path, DiskRepositoryFiles(path)) for path in paths if path.is_dir()]


def rule_accepted_findings(graph: ModuleGraph) -> Iterator[Issue]:
    """Yields an issue for a list that cannot be read and for each entry no finding matches."""
    path = graph.root / K_ACCEPTED_PATH
    if graph.list_error:
        yield Issue(path, 1, graph.list_error)
    for entry in graph.findings.stale:
        yield Issue(path, 1, f"found no more: {entry.label()}; remove the entry")


def _rule_of(rule: FindingRule) -> Callable[[ModuleGraph], Iterator[Issue]]:
    """Returns the rule of this checker that reports the open findings of one map rule."""

    def report(graph: ModuleGraph) -> Iterator[Issue]:
        """Yields an issue at the first line that shows each finding."""
        for finding in graph.findings.standing:
            if finding.card is rule.card:
                first = finding.where[0]
                yield Issue(graph.root / first.path, first.line,
                            f"{finding.message}; {rule.card.remedy}")

    return report


K_TABLE: Mapping[str, Rule] = {
    **{rule.card.name.replace("-", "_"): _rule_of(rule) for rule in gate_rules()},
    "accepted_findings": rule_accepted_findings,
}
K_CHECKER = Checker("Check a repository's dependency map.", collect, K_TABLE)


if __name__ == "__main__":
    sys.exit(run(K_CHECKER))
