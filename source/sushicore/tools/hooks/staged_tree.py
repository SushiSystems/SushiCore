# staged_tree.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Writes the files an index holds into a temporary folder, and removes the folder again.

Git writes the folder in the system's temporary directory, so the working tree and the folder
that holds the repository are read and never written.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from collections.abc import Mapping
from pathlib import Path

#: The name every staged folder starts with.
K_TREE_PREFIX = "sushicore-pre-commit-"


def differing_files(root: Path, environ: Mapping[str, str]) -> list[str] | None:
    """Returns the index entries whose disk copy differs from the index, or None when git fails."""
    done = subprocess.run(
        ["git", "-C", str(root), "diff", "--name-only", "--no-renames", "-z"],
        capture_output=True, text=True, env=dict(environ), check=False)
    if done.returncode != 0:
        return None
    return [name for name in done.stdout.split("\0") if name]


class StagedTree:
    """The files the index of the repository at *root* holds, written to a temporary folder.

    Submodules are left out: the index holds their commit, not their files.
    """

    def __init__(self, root: Path, environ: Mapping[str, str]) -> None:
        self.root = root.resolve()
        self.environ = dict(environ)
        self.path: Path | None = None

    def __enter__(self) -> StagedTree:
        return self

    def __exit__(self, *_: object) -> None:
        if self.path is not None:
            shutil.rmtree(self.path, ignore_errors=True)

    def write(self) -> str | None:
        """Writes every file of the index into a new temporary folder; returns why it failed, or None."""
        self.path = Path(tempfile.mkdtemp(prefix=K_TREE_PREFIX))
        done = subprocess.run(
            ["git", "-C", str(self.root), "checkout-index", "--all", "--force",
             f"--prefix={self.path.as_posix()}/"],
            capture_output=True, text=True, env=self.environ, check=False)
        if done.returncode != 0:
            return f"cannot write the index to {self.path}: {done.stderr.strip() or 'git failed'}"
        return None
