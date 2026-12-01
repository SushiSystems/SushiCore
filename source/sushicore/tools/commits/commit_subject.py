# commit_subject.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Decides whether a commit subject follows the form `type(scope): sentence` of the commits skill.

The commit-msg hook calls subject_problems() on every message it judges.
"""

from __future__ import annotations

import re

#: The commit types the commits skill allows.
K_TYPES = ("feat", "fix", "refactor", "perf", "test", "docs", "build", "chore")
#: The prefixes git writes itself, on a fixup, squash or amend commit and on a revert.
K_GIT_PREFIXES = ("fixup! ", "squash! ", "amend! ", 'Revert "')
#: The length a subject must stay under.
K_SUBJECT_LIMIT = 72
K_FORM = re.compile(r"^(?P<type>[a-z]+)\((?P<scope>[a-z0-9_.,/-]+)\)!?: (?P<sentence>\S.*)$")


def subject_problems(message: str) -> list[str]:
    """Returns what is wrong with the first line of a commit message; empty when it follows the form."""
    subject = message.strip().splitlines()[0].rstrip() if message.strip() else ""
    if subject.startswith(K_GIT_PREFIXES):
        return []
    match = K_FORM.match(subject)
    if match is None:
        return [f"the subject '{subject}' is not 'type(scope): sentence'"]
    problems: list[str] = []
    if match.group("type") not in K_TYPES:
        problems.append(f"the type '{match.group('type')}' is not one of {', '.join(K_TYPES)}")
    sentence = match.group("sentence")
    if sentence[0].isupper():
        problems.append("the subject sentence starts with a capital letter")
    if sentence.endswith("."):
        problems.append("the subject ends with a period")
    if len(subject) >= K_SUBJECT_LIMIT:
        problems.append(f"the subject is {len(subject)} characters; keep it under {K_SUBJECT_LIMIT}")
    return problems
