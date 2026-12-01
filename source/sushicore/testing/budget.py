# budget.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Decides the scope of a test run, runs the budget reader of the package and gates the run on it."""

from __future__ import annotations

import json
import sys
from collections.abc import Sequence
from pathlib import Path

from ..files import DiskFiles, Files
from .labels import K_DEFAULT_LABELS, LabelSelection
from .module_tests import ModuleTests
from .program_cases import programs_file
from .result_files import ResultFileError, case_names
from .shards import program_of
from .slow_rerun import SlowTestRerun

#: The module of the package that reads the times of a run against the budgets.
K_READER_MODULE = "sushicore.tools.testing.test_budget"

#: Where a repository lists the tests that already break a limit, below its root.
K_EXEMPTIONS = Path("tests") / "budget_exemptions.toml"

#: What the command says when the reader could not judge a run, such as a results file it cannot parse.
K_UNUSABLE_TEXT = "The budget reader could not judge the run; its error is printed above."


def scope_of(selection: LabelSelection, *, filtered: bool, every_size: bool, repeated: bool) -> str:
    """Returns the scope the budget reader judges a run by.

    ``default`` is the run of ``small`` and ``medium`` that nothing narrowed, ``large`` is a run
    of every size, and ``partial`` is any other, whose totals never gate.

    Args:
        selection: The labels the run selected.
        filtered: Whether a name filter narrowed the run.
    """
    if filtered or repeated:
        return "partial"
    if every_size:
        return "large"
    if selection.sizes == K_DEFAULT_LABELS and not selection.quarantined:
        return "default"
    return "partial"


def reader_command(root: Path, junit: Path, scope: str, wall_seconds: float,
                   rebuilt: bool = True, *, files: Files | None = None,
                   cases: Path | None = None, reruns: Sequence[Path] = (),
                   programs: Path | None = None, gate: bool = False,
                   list_over: Path | None = None) -> list[str]:
    """Returns the command that runs the budget reader of the package on a run of the repository at *root*.

    Args:
        scope: What :func:`scope_of` returned.
        rebuilt: Whether the tree was current when the run began; otherwise it never gates.
        cases: The folder of the GoogleTest XML files the shards wrote.
        reruns: The result files of tests run again alone.
        gate: Makes the reader exit 1 on a finding.
    """
    files = files if files is not None else DiskFiles()
    command = [sys.executable, "-m", K_READER_MODULE, str(junit), "--scope", scope,
               "--wall", f"{wall_seconds:.1f}", "--root", str(root)]
    if not rebuilt:
        command.append("--not-rebuilt")
    if cases is not None:
        command += ["--cases", str(cases)]
    for rerun in reruns:
        command += ["--rerun", str(rerun)]
    if programs is not None:
        command += ["--programs", str(programs)]
    if files.is_file(root / K_EXEMPTIONS):
        command += ["--exemptions", str(root / K_EXEMPTIONS)]
    if gate:
        command.append("--gate")
    if list_over is not None:
        command += ["--list-over", str(list_over)]
    return command


def program_map(cases: Path, files: Files) -> dict[str, str]:
    """Return the test program of each suite whose cases the shards of a run wrote into *cases*.

    The whole suite and each ``/`` part of it are keys, so a parametrised ``Prefix/Suite`` names its
    program by ``Prefix/Suite`` and by ``Suite``, the part the reader looks up.
    """
    programs: dict[str, str] = {}
    for path in files.children(cases):
        program = program_of(path.stem)
        if path.suffix != ".xml" or program is None:
            continue
        try:
            names = case_names(files.read_text(path))
        except ResultFileError:
            continue
        for name in names:
            suite = name.split(".")[0]
            for part in (suite, *suite.split("/")):
                programs[part] = program
    return programs


def judge_run(module: ModuleTests, tree: Path, junit: Path, scope: str, wall_seconds: float,
              rebuilt: bool = True, *, files: Files | None = None,
              cases: Path | None = None, rerun: Path | None = None) -> int:
    """Print the budget line of a run and return 1 when the run breaks a time limit, 0 otherwise.

    Tests over a limit run again alone and are judged by that time. A tree that was not
    current never gates, and nothing is judged without a JUnit file.

    Args:
        scope: What :func:`scope_of` returned.
        rerun: The results of the failed tests rerun alone.
    """
    files = files if files is not None else DiskFiles()
    root = module.project_root()
    console = module.console()
    if not files.is_file(junit):
        console.warn("The run wrote no JUnit file, so the budget line is skipped.")
        return 0
    present = cases if cases is not None and files.is_dir(cases) else None
    programs = None
    if present is not None:
        programs = programs_file(tree)
        files.write_text(programs, json.dumps(program_map(present, files), indent=2, sort_keys=True) + "\n")
    over_file = tree / "Testing" / "over_limit.txt"
    files.remove(over_file)
    failed_alone = (rerun,) if rerun is not None and (files.is_dir(rerun) or files.is_file(rerun)) else ()
    listing = reader_command(root, junit, scope, wall_seconds, rebuilt, files=files, cases=present,
                             programs=programs, reruns=failed_alone, list_over=over_file)
    code = module.run(listing, root)
    if code != 0:
        console.error(K_UNUSABLE_TEXT)
        return code
    over = [line for line in files.read_text(over_file).splitlines() if line] if files.is_file(over_file) else []
    reruns = failed_alone + SlowTestRerun(module, tree, files).rerun(over)
    command = reader_command(root, junit, scope, wall_seconds, rebuilt, files=files, cases=present,
                             programs=programs, reruns=reruns, gate=True)
    code = module.run(command, root)
    if code == 1:
        console.error("The run broke a time limit.")
    elif code != 0:
        console.error(K_UNUSABLE_TEXT)
    return code
