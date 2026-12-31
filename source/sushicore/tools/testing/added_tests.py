# added_tests.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Lists the test cases and test programs each commit of a range adds.

Usage: python -m sushicore.tools.testing.added_tests [--root ROOT] [--base REVISION]

A case that moves between files, or is renamed with its file, adds nothing; a benchmark is not a
case. The list is what a report on work that added tests names, as `testing` says.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Mapping
from pathlib import Path


from sushicore.tools import repo_settings as settings  # noqa: E402
from sushicore.tools.commits.history import Commit, commits_since  # noqa: E402
from sushicore.tools.testing.case_additions import added_cases, changed_test_files, texts_at  # noqa: E402

K_SINCE: str = getattr(settings, "K_TEST_ADDITIONS_SINCE", "")
K_PROGRAM = re.compile(
    getattr(settings, "K_TEST_PROGRAM_PATTERN", r"^[ \t]*(?:\w*add_test_program|add_executable)[ \t]*\("),
    re.MULTILINE)
K_BUILD_FILE = "CMakeLists.txt"


def _programs(text: str) -> int:
    """Returns how many test programs a build file declares."""
    return len(K_PROGRAM.findall(text))


def new_program_files(before: Mapping[Path, str], after: Mapping[Path, str]) -> list[Path]:
    """Returns the build files whose after-text declares a second test program or more, having gained one."""
    return [path for path, text in after.items() if path.name == K_BUILD_FILE
            and _programs(text) > max(1, _programs(before.get(path, "")))]


def added_programs(commit: Commit) -> list[Path]:
    """Returns the build files of a commit that end with a second test program or more, having gained one."""
    paths = changed_test_files(commit)
    return new_program_files(texts_at(commit.root, commit.parent, paths), texts_at(commit.root, commit.sha, paths))


def main(argv: list[str] | None = None) -> int:
    """Prints, for each commit after a base, the cases and the build files it adds; returns 0."""
    parser = argparse.ArgumentParser(description="List the test cases each commit of a range adds.")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="the repository root; default: .")
    parser.add_argument("--base", default=K_SINCE, help="the revision before the first commit to list")
    arguments = parser.parse_args(argv)
    if not arguments.base:
        print("no base: pass --base or set K_TEST_ADDITIONS_SINCE in tools/settings.py", file=sys.stderr)
        return 2
    for commit in commits_since(arguments.root, arguments.base):
        names = added_cases(commit)
        programs = added_programs(commit)
        if not names and not programs:
            continue
        print(f"{commit.sha[:9]} {commit.message.splitlines()[0]}")
        for name in names:
            print(f"    case {name}")
        for path in programs:
            print(f"    test program in {path.as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
