# test_accepted_findings.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the list of findings a repository keeps on purpose."""

from __future__ import annotations

import pytest

from sushicore.map.accepted_findings import K_ACCEPTED_PATH, AcceptedFindings
from sushicore.map.errors import AcceptedFindingsError
from sushicore.map.finding import Finding, RuleCard, Severity

from .sample_repository import MemoryRepositoryFiles


pytestmark = pytest.mark.small

K_CARD = RuleCard("cycle", Severity.VIOLATION, "Cycle", "why", "do")
K_NAMES = {"cycle", "unused"}
K_ENTRY = '[[accepted]]\nrule = "cycle"\nnames = ["b", "a"]\nreason = " planned "\n'
K_LIST = f"format_version = 1\n{K_ENTRY}"


def _finding(*modules: str) -> Finding:
    """Returns a finding of the rule `cycle` about *modules*."""
    return Finding(K_CARD, modules, " ".join(modules))


def test_sort_takes_an_accepted_finding_out_with_its_reason():
    """Matches the names in any order and leaves the other finding standing."""
    kept, other = _finding("a", "b"), _finding("a", "c")
    found = AcceptedFindings.parse(K_LIST, K_NAMES).sort([kept, other], K_NAMES)
    assert (found.standing, found.accepted, found.stale) == ((other,), ((kept, "planned"),), ())


def test_sort_does_not_accept_a_circle_that_grew():
    """Keeps a finding standing when it names one module more than the entry."""
    found = AcceptedFindings.parse(K_LIST, K_NAMES).sort([_finding("a", "b", "c")], K_NAMES)
    assert len(found.standing) == 1 and len(found.stale) == 1


def test_sort_matches_the_files_of_a_finding_that_names_files():
    """Compares files and not modules when the modules alone do not tell the finding apart."""
    finding = Finding(K_CARD, ("m",), "m", files=("a", "b"))
    assert AcceptedFindings.parse(K_LIST, K_NAMES).sort([finding], K_NAMES).standing == ()


def test_sort_calls_an_entry_stale_only_when_its_rule_ran():
    """Says nothing about an entry whose rule was not asked for."""
    accepted = AcceptedFindings.parse(K_LIST, K_NAMES)
    assert [one.label() for one in accepted.sort([], {"cycle"}).stale] == ["cycle a, b"]
    assert accepted.sort([], {"unused"}).stale == ()


def test_of_reads_the_file_of_the_repository_and_does_without_one():
    """Returns the entries of tools/accepted_findings.toml, and none where it is absent."""
    present = AcceptedFindings.of(MemoryRepositoryFiles({K_ACCEPTED_PATH: K_LIST}), K_NAMES)
    absent = AcceptedFindings.of(MemoryRepositoryFiles({}), K_NAMES)
    assert [len(one.sort([], K_NAMES).stale) for one in (present, absent)] == [1, 0]


@pytest.mark.parametrize(("text", "message"), [
    ("format_version = ", "Invalid value"),
    (K_ENTRY, "format_version is None, this reads 1"),
    ("format_version = 2\n", "format_version is 2, this reads 1"),
    ("format_version = 1\naccepted = 3\n", "must be"),
    ("format_version = 1\naccepted = [3]\n", "no rule is called `None`"),
    (K_LIST.replace("cycle", "nope"), "no rule is called `nope`"),
    (K_LIST.replace('["b", "a"]', "[]"), "`names` lists modules or files"),
    (K_LIST.replace(" planned ", " "), "needs a reason"),
    (K_LIST + K_ENTRY, "repeated: cycle a, b"),
], ids=["not toml", "no version", "newer version", "no tables", "no table", "unknown rule",
        "no names", "no reason", "repeated"])
def test_parse_refuses_a_list_it_cannot_trust(text, message):
    """Names the file and what is wrong with it."""
    with pytest.raises(AcceptedFindingsError, match=message) as raised:
        AcceptedFindings.parse(text, K_NAMES)
    assert str(raised.value).startswith(K_ACCEPTED_PATH)
