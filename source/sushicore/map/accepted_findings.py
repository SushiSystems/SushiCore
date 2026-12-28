# accepted_findings.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads the findings a repository keeps on purpose, and sorts what the rules find by them."""

from __future__ import annotations

import tomllib
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from typing import Any, final

from .errors import AcceptedFindingsError
from .finding import Finding
from .repository_files import RepositoryFiles


K_ACCEPTED_PATH = "tools/accepted_findings.toml"
K_FORMAT_VERSION = 1


@final
@dataclass(frozen=True, slots=True)
class Acceptance:
    """Holds one finding the owner keeps: its rule, the modules or files it names, and why."""

    rule: str
    names: frozenset[str]
    reason: str

    def covers(self, finding: Finding) -> bool:
        """Returns whether *finding* is the one meant, in whatever order it lists its names."""
        return finding.card.name == self.rule and frozenset(finding.names) == self.names

    def label(self) -> str:
        """Returns the rule and the names on one line, as messages call it."""
        return f"{self.rule} {', '.join(sorted(self.names))}"


@final
@dataclass(frozen=True, slots=True)
class SortedFindings:
    """Holds findings by what the owner decided: still open, or accepted with the reason."""

    standing: tuple[Finding, ...]
    accepted: tuple[tuple[Finding, str], ...] = ()
    #: The acceptances of the rules that ran which no finding matches any more.
    stale: tuple[Acceptance, ...] = ()


@final
class AcceptedFindings:
    """Holds the acceptances of one repository."""

    def __init__(self, entries: Sequence[Acceptance] = ()) -> None:
        """Keeps *entries*, each for another finding."""
        self._entries = tuple(entries)

    @classmethod
    def of(cls, files: RepositoryFiles, rules: Collection[str]) -> AcceptedFindings:
        """Returns the list the repository keeps, or an empty one when it keeps none.

        Raises:
            AcceptedFindingsError: When the file is not such a list, or names none of *rules*.
        """
        if K_ACCEPTED_PATH not in files.paths():
            return cls()
        return cls.parse(files.read(K_ACCEPTED_PATH), rules)

    @classmethod
    def parse(cls, text: str, rules: Collection[str]) -> AcceptedFindings:
        """Returns the list written in *text*; raises as `of` does."""
        try:
            data = tomllib.loads(text)
        except tomllib.TOMLDecodeError as error:
            raise AcceptedFindingsError(f"{K_ACCEPTED_PATH}: {error}") from error
        version = data.get("format_version")
        if version != K_FORMAT_VERSION:
            raise AcceptedFindingsError(
                f"{K_ACCEPTED_PATH}: format_version is {version}, this reads {K_FORMAT_VERSION}"
            )
        tables = data.get("accepted", [])
        if not isinstance(tables, list):
            raise AcceptedFindingsError(f"{K_ACCEPTED_PATH}: `accepted` must be [[accepted]] tables")
        entries: list[Acceptance] = []
        for table in tables:
            entry = _entry_of(table, rules)
            if any((entry.rule, entry.names) == (one.rule, one.names) for one in entries):
                raise AcceptedFindingsError(f"{K_ACCEPTED_PATH}: repeated: {entry.label()}")
            entries.append(entry)
        return cls(entries)

    def sort(self, findings: Sequence[Finding], rules: Collection[str]) -> SortedFindings:
        """Returns *findings*, all that the rules called *rules* found, by what was decided."""
        reasons = [
            (finding, next((one.reason for one in self._entries if one.covers(finding)), None))
            for finding in findings
        ]
        return SortedFindings(
            standing=tuple(finding for finding, reason in reasons if reason is None),
            accepted=tuple((finding, reason) for finding, reason in reasons if reason is not None),
            stale=tuple(
                one for one in self._entries
                if one.rule in rules and not any(one.covers(finding) for finding in findings)
            ),
        )


def _entry_of(table: Any, rules: Collection[str]) -> Acceptance:
    """Returns one entry of the file; raises AcceptedFindingsError when a field is wrong."""
    rule, names, reason = (
        (table.get("rule"), table.get("names"), table.get("reason"))
        if isinstance(table, dict) else (None, None, None)
    )
    if rule not in rules:
        raise AcceptedFindingsError(f"{K_ACCEPTED_PATH}: no rule is called `{rule}`")
    if not isinstance(names, list) or not names or not all(isinstance(one, str) for one in names):
        raise AcceptedFindingsError(f"{K_ACCEPTED_PATH}: {rule}: `names` lists modules or files")
    if not isinstance(reason, str) or not reason.strip():
        raise AcceptedFindingsError(f"{K_ACCEPTED_PATH}: {rule}: an entry needs a reason")
    return Acceptance(rule, frozenset(names), reason.strip())
