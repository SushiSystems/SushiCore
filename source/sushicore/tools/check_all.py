# check_all.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Runs every checker and the checker tests over a repository; prints what failed, and the notes.

The shared checkers run first, then the repository's own `tools/<area>/check_<what>.py`. A root
holding `source/sushicore` is checked by that package, not by an installed release.

Usage: python -m sushicore.tools.check_all [root]
"""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


from sushicore.tools import repo_settings as settings  # noqa: E402
from sushicore.tools.checking.checker import K_NOTE  # noqa: E402
from sushicore.tools.checking.known_findings import (  # noqa: E402
    K_BASELINE_FILE,
    K_ID_PATTERN,
    Entry,
    KnownFindingsError,
    apply_baseline,
    orphan_lines,
    read_baseline,
    split_retired,
    summary,
)
from sushicore.tools.commits.backlog_ids import open_ids  # noqa: E402
from sushicore.tools.own_source import K_RUNNING_PACKAGE, own_source, relaunch  # noqa: E402
from sushicore.tools.repo_settings import K_ROOT_VARIABLE  # noqa: E402

K_STAMP_PATH = ("sushicore", "verified")
#: The folder of a repository that holds its settings, its known findings and its own checkers.
K_REPO_TOOLS = Path("tools")
#: How many checks run at once.
K_WORKERS = min(8, os.cpu_count() or 1)
K_EXTRA_TEST_FOLDERS: tuple[str, ...] = getattr(settings, "K_EXTRA_TEST_FOLDERS", ())
#: The checkers of the package a repository runs beside the shared list, such as SushiCore's own.
K_PACKAGE_CHECKERS: tuple[str, ...] = getattr(settings, "K_PACKAGE_CHECKERS", ())
#: The variables that point git at a repository; a test suite runs without them.
K_REPOSITORY_VARIABLES: tuple[str, ...] = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_PREFIX",
    "GIT_NAMESPACE",
)
K_CHECKERS = (
    "documentation/check_source_comments.py",
    "documentation/check_docs_layout.py",
    "documentation/check_benchmark_page.py",
    "documentation/check_changelog.py",
    "documentation/check_backlog.py",
    "documentation/check_design_format.py",
    "documentation/check_design_topics.py",
    "documentation/check_module_install.py",
    "documentation/check_docs_truth.py",
    "documentation/check_docs_follow.py",
    "documentation/check_docs_facts.py",
    "documentation/check_agent_files.py",
    "layering/check_layering.py",
    "layering/check_agnostic.py",
    "layering/check_umbrella.py",
    "layering/check_module_graph.py",
    "testing/check_test_mirror.py",
    "testing/check_test_sizes.py",
    "testing/check_test_value.py",
    "testing/check_test_odr.py",
    "testing/check_probes.py",
    "logs/check_logging.py",
    "naming/check_acronyms.py",
    "ci/check_workflows.py",
    "checking/check_sushicore_pin.py",
    "security/check_secrets.py",
    "duplication/check_duplication.py",
    "unlinked/check_unlinked.py",
)


@dataclass(frozen=True, slots=True)
class Check:
    """Holds one check: its name, the command that runs it and whether it is a test suite."""

    name: str
    command: tuple[str, ...]
    is_suite: bool


def own_checker_names(found: Sequence[str]) -> tuple[str, ...]:
    """Returns the names among the found paths that are checkers the shared list does not name."""
    return tuple(
        name for name in found
        if PurePosixPath(name).name.startswith("check_")
        and name not in K_CHECKERS
        and not name.startswith("tests/")
    )


def module_of(name: str) -> str:
    """Returns the module a shared checker runs as, from its path under the shared tools."""
    return "sushicore.tools." + PurePosixPath(name).with_suffix("").as_posix().replace("/", ".")


def plan_checks(root: Path, tools: Path, interpreter: str, own: Sequence[str],
                suite_folders: Sequence[Path]) -> list[Check]:
    """Returns each check with its command: shared checkers, own ones, then test suites."""
    shared = [
        Check(name, (interpreter, "-m", module_of(name), str(root)), False)
        for name in (*K_CHECKERS, *K_PACKAGE_CHECKERS)
    ]
    owned = [
        Check(name, (interpreter, str(tools / name), str(root)), False)
        for name in own
    ]
    suites = [
        Check(_suite_name(root, tools, folder),
              (interpreter, "-m", "sushicore.tools.checking.run_suite", str(folder)), True)
        for folder in suite_folders
    ]
    return [*shared, *owned, *suites]


def take_notes(checks: Sequence[Check], results: Sequence[tuple[int, str]],
               ) -> tuple[list[tuple[int, str]], list[str]]:
    """Returns the results without the notes of the checkers, and the notes; a test suite has none."""
    kept: list[tuple[int, str]] = []
    notes: list[str] = []
    for check, (code, output) in zip(checks, results):
        lines = output.splitlines(keepends=True)
        found = [] if check.is_suite else [line for line in lines if line.startswith(K_NOTE)]
        notes += [line.rstrip() for line in found]
        kept.append((code, "".join(line for line in lines if line not in found)))
    return kept, notes


def report(checks: Sequence[Check], results: Sequence[tuple[int, str]], known: str = "",
           orphans: Sequence[str] = ()) -> tuple[list[str], int]:
    """Returns the lines to print for the failed checks, and the exit code.

    *known* ends the clean line, such as `; 3 known findings in 1 entry`; *orphans* are the lines
    for baseline entries that name no checker, which fail under the baseline file's own name.
    """
    failed = [check.name for check, (code, _) in zip(checks, results) if code != 0]
    lines = [f"== {check.name}\n{output}".rstrip()
             for check, (code, output) in zip(checks, results) if code != 0]
    if orphans:
        failed.append(K_BASELINE_FILE)
        lines.append("\n".join([f"== {K_BASELINE_FILE}", *orphans]))
    checkers = sum(not check.is_suite for check in checks)
    lines.append(f"failed: {', '.join(failed)}" if failed
                 else f"clean: {checkers} checkers, tests{known}")
    return lines, 1 if failed else 0


def main(argv: list[str] | None = None,
         run: Callable[[Sequence[Check]], list[tuple[int, str]]] | None = None) -> int:
    """Runs every check, all at once, and returns 1 when any of them failed.

    The checks read the repository and write nothing, so they run side by side; their output
    is printed in the order they are listed. *run* runs the planned checks; it defaults to the
    thread pool.
    """
    arguments = sys.argv[1:] if argv is None else argv
    flags = [argument for argument in arguments if argument.startswith("--")]
    paths = [argument for argument in arguments if not argument.startswith("--")]
    if flags:
        print("check_all: takes no option")
        return 1
    root = Path(paths[0]) if paths else Path.cwd()
    source = own_source(root, K_RUNNING_PACKAGE)
    if source is not None:
        return relaunch(source, "sushicore.tools.check_all", arguments)
    os.environ[K_ROOT_VARIABLE] = str(root.resolve())
    try:
        entries, retired = split_retired(read_baseline(root))
    except KnownFindingsError as error:
        print(error)
        return 1
    checks, results = run_plan(root, run)
    results, notes = take_notes(checks, results)
    names = [check.name for check in checks if not check.is_suite]
    lines, code = report(checks, _judged(root, checks, results, entries),
                         summary(entries), orphan_lines(entries, names))
    for line in (*(f"{K_NOTE}{line}" for line in retired), *notes, *lines):
        print(line)
    if code == 0:
        write_verified_stamp(root)
    return code


def write_verified_stamp(root: Path) -> Path | None:
    """Writes the hash of HEAD to `<git dir>/sushicore/verified` and returns the file.

    Returns None and writes nothing when *root* is not inside a git checkout or has no commit.
    """
    git_dir = _git_output(root, "rev-parse", "--git-dir")
    head = _git_output(root, "rev-parse", "HEAD")
    if git_dir is None or head is None:
        return None
    stamp = (root / git_dir).joinpath(*K_STAMP_PATH)
    stamp.parent.mkdir(parents=True, exist_ok=True)
    stamp.write_text(head + "\n", encoding="utf-8")
    return stamp


def _git_output(root: Path, *arguments: str) -> str | None:
    """Returns the stripped output of a git command run in *root*, or None when it fails."""
    try:
        completed = subprocess.run(["git", "-C", str(root), *arguments], capture_output=True,
                                   text=True, encoding="utf-8", check=False,
                                   env=suite_environment(os.environ))
    except OSError:
        return None
    return completed.stdout.strip() if completed.returncode == 0 else None


def run_plan(root: Path,
             run: Callable[[Sequence[Check]], list[tuple[int, str]]] | None = None,
             ) -> tuple[list[Check], list[tuple[int, str]]]:
    """Plans every check over a root, runs them and returns the checks with their raw results."""
    tools = root / K_REPO_TOOLS
    checks = plan_checks(root, tools, sys.executable, own_checker_names(_read_found(tools)),
                         _read_suite_folders(root))
    return checks, (run or _run_all)(checks)


def _judged(root: Path, checks: Sequence[Check], results: Sequence[tuple[int, str]],
            entries: Sequence[Entry]) -> list[tuple[int, str]]:
    """Returns the results with each checker's known findings taken out; test suites keep theirs."""
    if not entries:
        return list(results)
    open_backlog = open_ids(root, None) or None
    return [(code, output) if check.is_suite
            else apply_baseline(check.name, code, output, entries, K_ID_PATTERN, open_backlog)
            for check, (code, output) in zip(checks, results)]


def _suite_name(root: Path, tools: Path, folder: Path) -> str:
    """Returns the name of a test suite: `tests`, or `tests: <folder>` for another folder."""
    return "tests" if folder == tools / "tests" else f"tests: {folder.relative_to(root).as_posix()}"


def _read_found(tools: Path) -> list[str]:
    """Returns each check_*.py one folder below tools, relative to tools and in path order."""
    return [path.relative_to(tools).as_posix() for path in sorted(tools.glob("*/check_*.py"))]


def _read_suite_folders(root: Path) -> list[Path]:
    """Returns the test folders that exist: the tools' own, then the repository's extra ones."""
    candidates = [root / K_REPO_TOOLS / "tests", *(root / folder for folder in K_EXTRA_TEST_FOLDERS)]
    return [folder for folder in candidates if folder.is_dir()]


def suite_environment(environment: Mapping[str, str]) -> dict[str, str]:
    """Returns a copy of an environment without the variables that point git at a repository."""
    return {name: value for name, value in environment.items()
            if name not in K_REPOSITORY_VARIABLES}


def _run_check(command: Sequence[str],
               environment: Mapping[str, str] | None = None) -> tuple[int, str]:
    """Runs one check and returns its exit code and everything it printed, read as UTF-8."""
    base = os.environ if environment is None else environment
    completed = subprocess.run(list(command), capture_output=True, text=True, encoding="utf-8",
                               env={**base, "PYTHONIOENCODING": "utf-8"})
    return completed.returncode, f"{completed.stdout}{completed.stderr}"


def _run_checked(check: Check) -> tuple[int, str]:
    """Runs one check; a test suite runs without the variables that point git at a repository."""
    environment = suite_environment(os.environ) if check.is_suite else None
    return _run_check(check.command, environment)


def _run_all(checks: Sequence[Check]) -> list[tuple[int, str]]:
    """Runs every check on a thread pool and returns the results in the order of the checks."""
    with ThreadPoolExecutor(max_workers=K_WORKERS) as pool:
        return list(pool.map(_run_checked, checks))


if __name__ == "__main__":
    sys.exit(main())
