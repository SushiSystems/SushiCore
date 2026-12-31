# weakened_tests.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Lists what a change takes away from the tests: cases, assertions, and cases that now skip.

A case is known by its name, so one that moves between files loses nothing. One that is renamed with
its body unchanged is not listed either.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from sushicore.tools.testing.case_reader import K_BENCHMARK, Case, cases_of, is_test_file

#: What makes a test file skip a case, per suffix.
K_SKIP: dict[str, re.Pattern[str]] = {
    ".cpp": re.compile(r"\bGTEST_SKIP\b|\bDISABLED_\w+"),
    ".py": re.compile(r"\bmark\.(?:skip|skipif|xfail)\b|\bpytest\.(?:skip|xfail)\s*\(|\bunittest\.(?:skip\w*|expectedFailure)\b"
                      r"|\bself\.skipTest\s*\("),
    ".ts": re.compile(r"\b(?:it|test|describe)\.(?:skip|todo|fails)\b|\bx(?:it|test|describe)\s*\("),
    ".cs": re.compile(r"\[\s*Ignore\b|\bAssert\.(?:Ignore|Inconclusive)\s*\("),
    ".rs": re.compile(r"#\[\s*ignore\b"),
}
K_SAME_AS = {".cc": ".cpp", ".cxx": ".cpp", ".tsx": ".ts"}


@dataclass(frozen=True, slots=True)
class Held:
    """Holds what the cases of one name hold together: how many they are, their assertions and their bodies."""

    cases: int
    assertions: int
    digests: frozenset[str]


def _held(texts: Mapping[Path, str]) -> dict[str, Held]:
    """Returns what the cases of the test files hold, by the name of the case."""
    named: dict[str, list[Case]] = {}
    for path, text in texts.items():
        if is_test_file(path):
            for case in cases_of(path, text):
                if case.size != K_BENCHMARK:
                    named.setdefault(case.name, []).append(case)
    return {name: Held(len(cases), sum(case.assertions for case in cases), frozenset(case.digest for case in cases))
            for name, cases in named.items()}


def _skips(texts: Mapping[Path, str]) -> Counter[str]:
    """Returns how often each line that makes a case skip occurs, with its spaces collapsed."""
    lines: Counter[str] = Counter()
    for path, text in texts.items():
        pattern = K_SKIP.get(K_SAME_AS.get(path.suffix, path.suffix))
        if pattern is not None:
            lines.update(" ".join(line.split()) for line in text.splitlines() if pattern.search(line))
    return lines


def weakenings(before: Mapping[Path, str], after: Mapping[Path, str]) -> list[str]:
    """Returns a line for each case that is gone, asserts less or newly skips between two sets of test files."""
    prior, current = _held(before), _held(after)
    bodies = {digest for held in current.values() for digest in held.digests}
    found: list[str] = []
    for name, held in sorted(prior.items()):
        now = current.get(name)
        if now is None:
            if not held.digests <= bodies:
                found.append(f"{name} is gone, with {held.assertions} assertions")
        elif now.assertions < held.assertions:
            found.append(f"{name} had {held.assertions} assertions and has {now.assertions}")
    return found + [f"new skip: {line}" for line in sorted((_skips(after) - _skips(before)).elements())]
