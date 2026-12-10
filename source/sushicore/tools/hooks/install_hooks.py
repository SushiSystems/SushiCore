# install_hooks.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Points git at the tracked commit-msg hook and removes the pre-commit hook SushiCore once installed.

Usage: python -m sushicore.tools.hooks.install_hooks [repository root]

The repository's setup command runs it once per clone.
"""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

K_HOOKS_PATH = "tools/hooks"
K_RETIRED_HOOK = "pre-commit"
K_RETIRED_MARK = "sushicore.tools.hooks.pre_commit"
K_EXIT_DONE = 0
K_EXIT_FAILED = 1


@dataclass(frozen=True, slots=True)
class Outcome:
    """Holds how an installation ended: the exit code, and what to print on stdout and on stderr."""

    code: int
    out: str
    err: str


def hooks_path_command(root: Path) -> list[str]:
    """Returns the git command that sets core.hooksPath of the repository at root."""
    return ["git", "-C", str(root), "config", "core.hooksPath", K_HOOKS_PATH]


def git_dir_command(root: Path) -> list[str]:
    """Returns the git command that prints the absolute git folder every worktree of root shares."""
    return ["git", "-C", str(root), "rev-parse", "--path-format=absolute", "--git-common-dir"]


def root_of(arguments: Sequence[str], current: Path) -> Path:
    """Returns the repository named by the first argument, or *current* when there is none."""
    return Path(arguments[0]) if arguments else current


def retired_hook_places(root: Path, git_dir: Path | None) -> list[Path]:
    """Returns where an earlier installation left a pre-commit hook: the tracked folder and git's own."""
    places = [root / K_HOOKS_PATH / K_RETIRED_HOOK]
    if git_dir is not None:
        places.append(git_dir / "hooks" / K_RETIRED_HOOK)
    return places


def is_retired_hook(text: str) -> bool:
    """Returns whether a hook's text runs the pre-commit check SushiCore no longer has."""
    return K_RETIRED_MARK in text


def outcome_of(root: Path, accepted: bool, removed: Sequence[Path] = ()) -> Outcome:
    """Returns what to report once git has accepted the hooks path of root or refused it."""
    if not accepted:
        return Outcome(K_EXIT_FAILED, "", f"cannot set core.hooksPath in {root}; is it a git repository?")
    lines = [f"git now runs the commit-msg hook in {K_HOOKS_PATH}"]
    lines += [f"removed the old pre-commit hook {path.as_posix()}" for path in removed]
    return Outcome(K_EXIT_DONE, "\n".join(lines), "")


def install(root: Path) -> bool:
    """Sets core.hooksPath of the repository at root to the tracked hooks folder; returns whether git accepted it."""
    completed = subprocess.run(hooks_path_command(root), capture_output=True, text=True)
    return completed.returncode == 0


def remove_retired_hooks(root: Path) -> list[Path]:
    """Deletes each pre-commit hook of root that runs the removed check; returns the paths deleted."""
    completed = subprocess.run(git_dir_command(root), capture_output=True, text=True)
    named = completed.stdout.strip()
    git_dir = Path(named) if completed.returncode == 0 and named else None
    removed = []
    for path in retired_hook_places(root, git_dir):
        if path.is_file() and is_retired_hook(path.read_text(encoding="utf-8", errors="replace")):
            path.unlink()
            removed.append(path)
    return removed


def main(argv: list[str] | None = None) -> int:
    """Installs the hooks of the repository named on the command line, or of the current folder."""
    arguments = sys.argv[1:] if argv is None else argv
    root = root_of(arguments, Path.cwd())
    accepted = install(root)
    outcome = outcome_of(root, accepted, remove_retired_hooks(root) if accepted else ())
    if outcome.out:
        print(outcome.out)
    if outcome.err:
        print(outcome.err, file=sys.stderr)
    return outcome.code


if __name__ == "__main__":
    sys.exit(main())
