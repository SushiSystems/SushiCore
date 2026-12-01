# own_source.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Chooses the sushicore package that checks a root: the root's own source, when it holds one."""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

#: The folder of a repository that holds the sushicore package as source, relative to its root.
K_OWN_SOURCE = Path("source")
#: The folder of the package that runs this module.
K_RUNNING_PACKAGE = Path(__file__).resolve().parents[1]


def own_source(root: Path, running: Path) -> Path | None:
    """Returns the source folder of the sushicore package *root* holds when *running* is not it, or None.

    *running* is the folder of the sushicore package this process imported.
    """
    source = root.resolve() / K_OWN_SOURCE
    if not (source / "sushicore" / "__init__.py").is_file():
        return None
    return None if running.resolve() == source / "sushicore" else source


def source_environment(environment: Mapping[str, str], source: Path) -> dict[str, str]:
    """Returns a copy of an environment with *source* first on the import path."""
    earlier = environment.get("PYTHONPATH")
    return {**environment, "PYTHONPATH": os.pathsep.join([str(source), *([earlier] if earlier else [])])}


def relaunch(source: Path, module: str, arguments: Sequence[str]) -> int:
    """Runs *module* again with the sushicore package of *source* and returns its exit code."""
    completed = subprocess.run([sys.executable, "-m", module, *arguments],
                               env=source_environment(os.environ, source), check=False)
    return completed.returncode
