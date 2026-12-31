# case_additions.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Works out the test cases a commit adds, without the settings of the repository.

A case that moves between files, or is renamed with its file, adds nothing; a benchmark is not a case.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path

from sushicore.tools.checking.tests_tree import K_TEST_FOLDERS
from sushicore.tools.commits.history import Commit, git
from sushicore.tools.testing.case_reader import K_BENCHMARK, Case, cases_of, is_test_file


def under_test_folders(names: Sequence[str]) -> list[Path]:
    """Returns the paths, of those names, that lie below a test folder."""
    paths = [Path(name) for name in names if name]
    return [path for path in paths if any(path.parts[:len(Path(folder).parts)] == Path(folder).parts
                                          for folder in K_TEST_FOLDERS)]


def _cases(texts: Mapping[Path, str]) -> list[Case]:
    """Returns the cases the test files of a revision hold, benchmarks left out."""
    return [case for path, text in texts.items() if is_test_file(path)
            for case in cases_of(path, text) if case.size != K_BENCHMARK]


def new_case_names(before: Mapping[Path, str], after: Mapping[Path, str]) -> list[str]:
    """Returns the sorted names of the cases that the after-texts add to the before-texts.

    A case that keeps its name is not new, whatever file it sits in and however its body changes. One
    with a new name is not new either when a case with the same body went away in the change, which is
    a rename. A copy under a new name leaves the original in place, so it counts.
    """
    prior = _cases(before)
    current = _cases(after)
    pool = Counter(case.name for case in prior)
    unmatched: list[Case] = []
    for case in current:
        if pool[case.name] > 0:
            pool[case.name] -= 1
        else:
            unmatched.append(case)
    gone: Counter[str] = Counter()
    for case in prior:
        if pool[case.name] > 0:
            pool[case.name] -= 1
            gone[case.digest] += 1
    added: list[str] = []
    for case in unmatched:
        if gone[case.digest] > 0:
            gone[case.digest] -= 1
        else:
            added.append(case.name)
    return sorted(added)


def changed_test_files(commit: Commit) -> list[Path]:
    """Returns the files a commit adds, edits or removes under a test folder."""
    listing = git(commit.root, "diff", "--name-only", "-z", commit.parent, commit.sha) or ""
    return under_test_folders(listing.split("\0"))


def texts_at(root: Path, revision: str, paths: Sequence[Path]) -> dict[Path, str]:
    """Returns the text of each path at a revision, "" being the index; a path the revision lacks is left out."""
    texts: dict[Path, str] = {}
    for path in paths:
        text = git(root, "show", f"{revision}:{path.as_posix()}")
        if text is not None:
            texts[path] = text
    return texts


def added_cases(commit: Commit) -> list[str]:
    """Returns the sorted names of the cases a commit adds."""
    paths = changed_test_files(commit)
    return new_case_names(texts_at(commit.root, commit.parent, paths), texts_at(commit.root, commit.sha, paths))
