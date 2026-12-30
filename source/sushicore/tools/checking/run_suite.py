# run_suite.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Runs the unittest files of a folder side by side, one process per file name.

Usage: python -m sushicore.tools.checking.run_suite <folder>

It takes about as long as the slowest file, prints the output of each failed one and exits 1 when
any failed. A file name under which unittest finds no test fails too.
"""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

K_WORKERS = min(8, os.cpu_count() or 1)
K_PATTERN = "test_*.py"
#: What unittest exits with when no test ran, from Python 3.12 on.
K_NO_TESTS_RAN = 5
#: What unittest writes then in every release, unless it skipped the tests it found.
K_RAN_NONE = "Ran 0 tests in "
K_SKIPPED = "skipped="
K_NO_TEST = ("no test ran: this suite runs the unittest cases of a folder and of its packages, "
             "and found none under this file name")
K_SEPARATOR = "\n"


def test_file_names(folder: Path) -> list[str]:
    """Returns the distinct names of the test files below *folder*, sorted."""
    return sorted({path.name for path in folder.rglob(K_PATTERN) if path.is_file()})


def ran_nothing(code: int, output: str) -> bool:
    """Returns whether an exit code of unittest and its output say that it found no test."""
    return code == K_NO_TESTS_RAN or (code == 0 and K_RAN_NONE in output and K_SKIPPED not in output)


def run_file(interpreter: str, folder: Path, name: str) -> tuple[int, str]:
    """Runs the tests of one file name below *folder*; returns the exit code and its output."""
    done = subprocess.run(
        [interpreter, "-m", "unittest", "discover", "-q", "-s", str(folder), "-p", name],
        capture_output=True, text=True, encoding="utf-8", check=False)
    output = f"{done.stdout}{done.stderr}"
    if ran_nothing(done.returncode, output):
        return K_NO_TESTS_RAN, K_NO_TEST
    return done.returncode, output


def run_folder(interpreter: str, folder: Path) -> tuple[int, str]:
    """Runs every test file of *folder* side by side; returns 1 and the failed output, or 0."""
    names = test_file_names(folder)
    with ThreadPoolExecutor(max_workers=K_WORKERS) as pool:
        results = list(pool.map(lambda name: run_file(interpreter, folder, name), names))
    failed = [f"== {name}\n{output}".rstrip()
              for name, (code, output) in zip(names, results) if code != 0]
    return (1, K_SEPARATOR.join(failed)) if failed else (0, "")


def main(argv: Sequence[str] | None = None) -> int:
    """Runs the folder named by the argument and prints what failed."""
    arguments = sys.argv[1:] if argv is None else list(argv)
    if len(arguments) != 1:
        print("usage: run_suite.py <folder>")
        return 2
    code, output = run_folder(sys.executable, Path(arguments[0]))
    if output:
        print(output)
    return code


if __name__ == "__main__":
    sys.exit(main())
