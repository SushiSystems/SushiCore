# commit_msg.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Refuses a commit message whose subject breaks the form, or whose change leaves a page or a test behind.

Usage: python -m sushicore.tools.hooks.commit_msg MESSAGE_FILE

Git runs it as the commit-msg hook. An accepted commit lists the records it leaves as they were and,
for a fix or a feature, what it takes from the tests. An amend is judged against HEAD's parent.
"""

from __future__ import annotations

import os
import sys
import time
from collections.abc import Mapping
from pathlib import Path


from sushicore.tools.commits import commit_subject, tests_trailer  # noqa: E402
from sushicore.tools.commits.history import git  # noqa: E402
from sushicore.tools.documentation import docs_follow  # noqa: E402
from sushicore.tools.documentation.docs_follow import Follow  # noqa: E402
from sushicore.tools.hooks.record_reminder import RecordsError, read_reminders, reminder_lines  # noqa: E402
from sushicore.tools.testing.case_additions import texts_at, under_test_folders  # noqa: E402
from sushicore.tools.testing.weakened_tests import weakenings  # noqa: E402

K_EXIT_CLEAN = 0
K_EXIT_REFUSED = 1
K_COMMENT = "#"
K_MERGE = "Merge "
K_PARENT = "HEAD"
K_AMENDED_PARENT = "HEAD^"
K_AMEND_MIN_AGE_S = 2
K_WEAKENED = "the commit passes; the tests hold less than before, which only a changed promise allows:"
K_INDEX = ""
K_REMINDER = "the commit passes; it touches records it does not update:"


def strip_comments(text: str) -> str:
    """Returns a message file's text without git's comment lines."""
    return "\n".join(line for line in text.splitlines() if not line.startswith(K_COMMENT))


def is_merge(message: str) -> bool:
    """Returns whether a message is a merge commit's, which the hook leaves alone."""
    return message.startswith(K_MERGE)


def is_amend(root: Path, environ: Mapping[str, str], now: float | None = None) -> bool:
    """Returns whether the commit being made replaces HEAD, which git marks by giving it HEAD's author date.

    A new commit made in the same second as HEAD carries the same date, so a HEAD younger than
    `K_AMEND_MIN_AGE_S` seconds is taken for a parent and judged the stricter way.
    """
    given = environ.get("GIT_AUTHOR_DATE", "").lstrip("@")
    head = (git(root, "log", "-1", "--format=%ad", "--date=raw", K_PARENT) or "").strip()
    if not given or given != head:
        return False
    return (time.time() if now is None else now) - int(head.split()[0]) > K_AMEND_MIN_AGE_S


def commit_problems(message: str, follow: Follow | None) -> list[str]:
    """Returns what is wrong with a commit being made; empty when the hook accepts it.

    *follow* is the staged change as the page rules read it, and None when pages need not follow.
    """
    problems = commit_subject.subject_problems(message)
    if follow is not None:
        problems += docs_follow.page_problems(follow)
    return problems


def refusal_lines(problems: list[str]) -> list[str]:
    """Returns the line printed for each problem."""
    return [f"commit refused: {problem}" for problem in problems]


def _read_follow(root: Path, message: str, parent: str) -> Follow | None:
    """Returns the staged change against *parent* as the page rules read it, or None when no base is set for the pages."""
    if not docs_follow.K_SINCE:
        return None
    listing = git(root, "diff", "--cached", "--name-status", "-M", parent) or ""
    return docs_follow.read_follow(root, docs_follow.parse_changes(listing), message, parent, None)


def record_lines(root: Path, parent: str) -> list[str]:
    """Returns the lines about the records the staged change against *parent* leaves as they were."""
    listing = git(root, "diff", "--cached", "--name-only", "-z", parent) or ""
    try:
        reminders = read_reminders(root, [path for path in listing.split("\0") if path])
    except RecordsError as error:
        return [f"records not checked: {error}"]
    return [K_REMINDER, *reminder_lines(reminders)] if reminders else []


def weakened_lines(root: Path, message: str, parent: str) -> list[str]:
    """Returns the lines about what a staged fix or feature takes away from the tests of *parent*."""
    if tests_trailer.tested_type(message) is None:
        return []
    listing = git(root, "diff", "--cached", "--name-only", "--no-renames", "-z", parent) or ""
    paths = under_test_folders(listing.split("\0"))
    found = weakenings(texts_at(root, parent, paths), texts_at(root, K_INDEX, paths))
    return [K_WEAKENED, *(f"  {line}" for line in found)] if found else []


def main(argv: list[str] | None = None) -> int:
    """Returns 1 and prints each fault when the message in the given file breaks the rule."""
    arguments = sys.argv[1:] if argv is None else argv
    if len(arguments) != 1:
        print("usage: commit_msg.py MESSAGE_FILE", file=sys.stderr)
        return K_EXIT_REFUSED
    message = strip_comments(Path(arguments[0]).read_text(encoding="utf-8", errors="replace"))
    if is_merge(message):
        return K_EXIT_CLEAN
    root = Path.cwd()
    parent = K_AMENDED_PARENT if is_amend(root, os.environ) else K_PARENT
    problems = commit_problems(message, _read_follow(root, message, parent))
    if tests_trailer.K_TESTS_LINE:
        staged = (git(root, "diff", "--cached", "--name-only") or "").splitlines()
        problems += tests_trailer.tests_problems(message, staged)
    for line in refusal_lines(problems) or [*weakened_lines(root, message, parent), *record_lines(root, parent)]:
        print(line, file=sys.stderr)
    return K_EXIT_REFUSED if problems else K_EXIT_CLEAN


if __name__ == "__main__":
    sys.exit(main())
