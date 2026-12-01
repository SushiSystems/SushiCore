# check_workflows.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Checks the workflow files under .github/workflows/ for what GitHub rejects and for the check command on each platform.

Usage: python -m sushicore.tools.ci.check_workflows [repository root] [--report] [--rule NAME]
"""

from __future__ import annotations

import re
import sys
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path


from sushicore.tools import repo_settings as settings  # noqa: E402
from sushicore.tools.checking.checker import Checker, Issue, run  # noqa: E402
from sushicore.tools.checking.ignored_paths import drop_ignored  # noqa: E402
from sushicore.tools.checking.source_file import SourceFile, read_files  # noqa: E402

K_WORKFLOW_FOLDER = ".github/workflows"
K_WORKFLOW_SUFFIXES = (".yml", ".yaml")
K_KEY_LINE = re.compile(r"""^(?P<indent>\s*)(?P<dash>-\s+)?(?P<key>[^\s#'"\-][^:#]*|"[^"]*"|'[^']*')\s*:(?:\s|$)""")
K_BLOCK_SCALAR = re.compile(r":\s*[|>][+-]?\d*\s*(?:#.*)?$")
#: The command a workflow runs to check the repository.
K_CHECK_COMMAND: str = getattr(settings, "K_CI_CHECK_COMMAND", "python -m sushicore.tools check")
#: The runner label prefixes of the platforms on which a workflow runs the check command.
K_PLATFORMS: tuple[str, ...] = getattr(settings, "K_CI_PLATFORMS", ("ubuntu", "windows"))
K_LOCAL_CALL = re.compile(r"^\s*uses:\s*['\"]?\./\.github/workflows/")
K_RUNS_ON = re.compile(r"^\s*runs-on:\s*(?P<value>.*?)\s*(?:#.*)?$")
K_MATRIX_REFERENCE = re.compile(r"\$\{\{\s*matrix\.(?P<key>[\w-]+)\s*\}\}")


def rule_duplicate_key(workflow: SourceFile) -> Iterator[Issue]:
    """Yields an issue for each mapping key written twice in one block mapping.

    GitHub refuses the whole file for it, so no job starts and the run reads as a file issue;
    YAML libraries accept it and keep the last value, which hides the fault from a parse check.
    """
    scopes: dict[int, set[str]] = {}
    scalar_indent: int | None = None
    for number, line in enumerate(workflow.text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        if scalar_indent is not None:
            if indent > scalar_indent:
                continue
            scalar_indent = None
        match = K_KEY_LINE.match(line)
        if match is None:
            continue
        mapping_indent = indent + len(match.group("dash") or "")
        for deeper in [key for key in scopes if key > mapping_indent]:
            del scopes[deeper]
        if match.group("dash"):
            scopes[mapping_indent] = set()
        keys = scopes.setdefault(mapping_indent, set())
        key = match.group("key").strip()
        if key in keys:
            yield Issue(workflow.path, number, f"key '{key}' appears twice in one mapping")
        keys.add(key)
        if K_BLOCK_SCALAR.search(stripped):
            scalar_indent = indent


@dataclass(frozen=True, slots=True)
class _Job:
    """Holds one job of a workflow: its key, the line of the key, and the lines below it."""

    name: str
    line: int
    lines: tuple[str, ...]


def rule_check_command_missing(workflow: SourceFile) -> Iterator[Issue]:
    """Yields an issue for a workflow in which no job runs the check command or calls a workflow of this repository."""
    jobs = _read_jobs(workflow.text)
    if any(_calls_local_workflow(job) or _runs_check(job) for job in jobs):
        return
    yield Issue(workflow.path, jobs[0].line if jobs else 1,
                f"no job runs '{K_CHECK_COMMAND}' or calls a workflow of this repository")


def rule_platform_missing(workflow: SourceFile) -> Iterator[Issue]:
    """Yields an issue for each required platform on which no job of the workflow runs the check command."""
    checking = [job for job in _read_jobs(workflow.text) if _runs_check(job)]
    if not checking:
        return
    labels = {label for job in checking for label in _runner_labels(job)}
    for platform in K_PLATFORMS:
        if not any(label.startswith(platform) for label in labels):
            yield Issue(workflow.path, checking[0].line, f"no job runs '{K_CHECK_COMMAND}' on {platform}")


def _read_jobs(text: str) -> list[_Job]:
    """Returns the jobs under the top-level `jobs:` key of a workflow text."""
    heads: list[tuple[str, int]] = []
    bodies: list[list[str]] = []
    job_indent: int | None = None
    inside = False
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        if indent == 0:
            inside = stripped.startswith("jobs:")
            continue
        if not inside:
            continue
        job_indent = indent if job_indent is None else job_indent
        if indent == job_indent:
            heads.append((stripped.split(":", 1)[0].strip(), number))
            bodies.append([])
        elif bodies:
            bodies[-1].append(line)
    return [_Job(name, number, tuple(body)) for (name, number), body in zip(heads, bodies)]


def _calls_local_workflow(job: _Job) -> bool:
    """Returns whether a job calls a reusable workflow of this repository, which is checked on its own."""
    return any(K_LOCAL_CALL.match(line) for line in job.lines)


def _runs_check(job: _Job) -> bool:
    """Returns whether a line of a job's `run` steps starts with the check command."""
    for line in job.lines:
        command = line.strip().removeprefix("- ").strip()
        if command.startswith("run:"):
            command = command.removeprefix("run:").strip().strip("'\"")
        if command.startswith(K_CHECK_COMMAND):
            return True
    return False


def _runner_labels(job: _Job) -> set[str]:
    """Returns the runner labels a job's `runs-on` names, through its matrix where it names one."""
    labels: set[str] = set()
    for line in job.lines:
        match = K_RUNS_ON.match(line)
        if match is None:
            continue
        value = match.group("value")
        reference = K_MATRIX_REFERENCE.search(value)
        labels |= _matrix_values(job, reference.group("key")) if reference else _list_values(value)
    return labels


def _matrix_values(job: _Job, key: str) -> set[str]:
    """Returns every value a job gives *key*, inline, as a flow list or as a block list below it."""
    pattern = re.compile(rf"^\s*(?:-\s+)?{re.escape(key)}:\s*(?P<value>.*?)\s*(?:#.*)?$")
    values: set[str] = set()
    for index, line in enumerate(job.lines):
        match = pattern.match(line)
        if match is None:
            continue
        if match.group("value"):
            values |= _list_values(match.group("value"))
            continue
        for item in job.lines[index + 1:]:
            if not item.strip().startswith("- "):
                break
            values |= _list_values(item.strip().removeprefix("- "))
    return values


def _list_values(value: str) -> set[str]:
    """Returns the lower-case items of a YAML scalar or flow list, without quotes."""
    items = value.strip().removeprefix("[").removesuffix("]").split(",")
    return {item.strip().strip("'\"").lower() for item in items if item.strip()}


def _read_paths(root: Path) -> list[Path]:
    """Returns the workflow files under one repository root that git does not ignore."""
    folder = root / K_WORKFLOW_FOLDER
    if not folder.is_dir():
        return []
    return drop_ignored(root, sorted(path for path in folder.iterdir() if path.suffix in K_WORKFLOW_SUFFIXES))


def collect(paths: list[Path]) -> Iterable[SourceFile]:
    """Returns each workflow file under the given repository roots that git tracks, as text."""
    found: list[Path] = []
    for root in (path for path in paths if path.is_dir()):
        found.extend(_read_paths(root))
    return read_files(found, lambda _: True)


K_CHECKER = Checker(
    description="Checks workflow files for what GitHub rejects and for the check command on each platform.",
    collect=collect,
    rules={
        "rule_duplicate_key": rule_duplicate_key,
        "rule_check_command_missing": rule_check_command_missing,
        "rule_platform_missing": rule_platform_missing,
    },
)

if __name__ == "__main__":
    sys.exit(run(K_CHECKER))
