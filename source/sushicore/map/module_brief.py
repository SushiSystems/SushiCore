# module_brief.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Gathers what a person or an agent needs to know before changing one module."""

from __future__ import annotations

import posixpath
from collections import Counter
from collections.abc import Iterable, Iterator, Sequence
from typing import Any

from .dependency_analysis import Relation
from .evidence import Evidence
from .finding import Finding
from .model import Module
from .problem_report import finding_payload


K_ENTRY_FILES = 8


def brief_payload(
    evidence: Evidence, module: Module, findings: Sequence[Finding]
) -> dict[str, Any]:
    """Returns the place of *module* in the repository, with those of *findings* that name it."""
    repository, analysis = evidence.repository, evidence.analysis
    directory = module.directory
    readme = posixpath.join(directory, "README.md")
    dependents = analysis.dependents(directory)
    return {
        "name": module.name,
        "directory": directory,
        "kind": module.kind.value,
        "tier": repository.tiers.tier_of(directory),
        "files": sum(1 for owner in repository.owners.values() if owner == directory),
        "readme": readme if readme in repository.documents else None,
        "recent_commits": evidence.changes[directory],
        "depends_on": [_end(r, r.target) for r in analysis.dependencies(directory)],
        "used_by": [_end(r, r.source) for r in dependents if analysis.ships(r.source)],
        "tested_by": [r.source for r in dependents if not analysis.ships(r.source)],
        "entry_files": _entry_files(evidence, directory),
        "findings": [finding_payload(f) for f in findings if directory in f.modules],
    }


def brief_lines(brief: dict[str, Any]) -> Iterator[str]:
    """Yields the text form of what `brief_payload` returned."""
    about = [
        brief["kind"],
        brief["tier"],
        f"{brief['files']} files",
        f"{brief['recent_commits']} recent commits",
    ]
    yield f"{brief['name']}  ({brief['directory']})"
    yield f"  {', '.join(part for part in about if part)}"
    if brief["readme"]:
        yield f"  read first: {brief['readme']}"
    yield from _section("used by", (_end_line(end) for end in brief["used_by"]))
    yield from _section("depends on", (_end_line(end) for end in brief["depends_on"]))
    yield from _section("tested by", brief["tested_by"])
    yield from _section(
        "files others include", (f"{one['path']}  {one['users']}" for one in brief["entry_files"])
    )
    yield from _section(
        "findings", (f"[{one['rule']}] {one['message']}" for one in brief["findings"])
    )


def _section(title: str, lines: Iterable[str]) -> Iterator[str]:
    """Yields *title* with the number of *lines*, then the lines below it."""
    listed = list(lines)
    yield f"  {title}: {len(listed)}"
    for line in listed:
        yield f"    {line}"


def _end(relation: Relation, other: str) -> dict[str, Any]:
    """Returns the far end of *relation* with how strong it is and one line that makes it."""
    where = relation.first_include or (relation.link.where if relation.link else None)
    return {
        "directory": other, "includes": relation.includes, "where": str(where) if where else None
    }


def _end_line(end: dict[str, Any]) -> str:
    """Returns one line about what `_end` returned."""
    return f"{end['directory']}  {end['includes']} includes  {end['where'] or ''}".rstrip()


def _entry_files(evidence: Evidence, directory: str) -> list[dict[str, Any]]:
    """Returns the module's files that the most files outside it include."""
    owners = evidence.repository.owners
    counts = Counter(
        include.target
        for include in evidence.repository.includes
        if owners.get(include.target) == directory and owners.get(include.source) != directory
    )
    ordered = sorted(counts.items(), key=lambda one: (-one[1], one[0]))
    return [{"path": path, "users": count} for path, count in ordered[:K_ENTRY_FILES]]
