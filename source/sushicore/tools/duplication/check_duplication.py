# check_duplication.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Prints the code a change copies from another place of the repository; it never fails.

Usage: python -m sushicore.tools.duplication.check_duplication [repository root]

A line counts as changed when it differs from the last commit the remote holds. The clones are of
K_CLONE_TOKENS tokens or more, and at most K_SHOWN of them are printed, the longest first.
"""

from __future__ import annotations

import sys
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path


from sushicore.tools.checking.checker import Checker, Issue, run  # noqa: E402
from sushicore.tools.checking.ignored_paths import owned_files  # noqa: E402
from sushicore.tools.checking.source_file import SourceFile, read_files  # noqa: E402
from sushicore.tools.duplication.clones import clones_of  # noqa: E402
from sushicore.tools.testing.changed_lines import changed_lines, unpublished_base  # noqa: E402
from sushicore.vendored_paths import is_vendored_path  # noqa: E402

K_SOURCE_SUFFIXES = frozenset({
    ".c", ".cc", ".cpp", ".cxx", ".h", ".hpp", ".inl", ".glsl", ".comp", ".vert", ".frag",
    ".py", ".rs", ".ts", ".tsx", ".cs",
})
K_SHOWN = 10


@dataclass(frozen=True, slots=True)
class Change:
    """Holds a repository's root, the lines a change writes and the sources they are compared with."""

    root: Path
    changed: dict[Path, frozenset[int]]
    sources: tuple[SourceFile, ...]


def advice_copied_code(change: Change) -> Iterator[Issue]:
    """Yields an issue for each of the longest runs of code a change shares with another place."""
    clones = clones_of(change.changed, change.sources)
    for clone in clones[:K_SHOWN]:
        other = clone.other.relative_to(change.root).as_posix()
        yield Issue(clone.path, clone.first,
                    f"lines {clone.first} to {clone.last} are also in {other}:{clone.other_first} "
                    f"({clone.tokens} tokens); if one change would touch both, keep one of them")
    if len(clones) > K_SHOWN:
        yield Issue(change.root, 1, f"{len(clones) - K_SHOWN} shorter copies are not shown")


def _is_source(root: Path, path: Path) -> bool:
    """Returns whether a file is source of the repository's own."""
    return path.suffix in K_SOURCE_SUFFIXES and not is_vendored_path(path.relative_to(root).as_posix())


def collect(paths: list[Path]) -> Iterable[Change]:
    """Returns the change of each repository that changed a source file; the others are read no further."""
    changes: list[Change] = []
    for root in (path for path in paths if path.is_dir()):
        base = unpublished_base(root)
        if base is None:
            continue
        changed = {path: lines for path, lines in changed_lines(root, base).items() if _is_source(root, path)}
        if changed:
            changes.append(Change(root, changed, read_files(owned_files(root), lambda path: _is_source(root, path))))
    return changes


K_CHECKER = Checker(
    description="Prints the code a change copies from another place of the repository; it never fails.",
    collect=collect,
    rules={},
    advice={"advice_copied_code": advice_copied_code},
)

if __name__ == "__main__":
    sys.exit(run(K_CHECKER))
