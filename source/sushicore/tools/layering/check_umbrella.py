# check_umbrella.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Checks the umbrella-header rule of a C++ repository.

No module file includes an umbrella, an umbrella holds no excluded or umbrella header, and every other
public header is in one. The K_UMBRELLA_* names in tools/settings.py give them; none listed, no check.

Usage: python -m sushicore.tools.layering.check_umbrella [repository root] [--report] [--rule NAME]
"""

from __future__ import annotations

import re
import sys
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

from sushicore.tools import repo_settings as settings  # noqa: E402
from sushicore.tools.checking.checker import Checker, Issue, run  # noqa: E402
from sushicore.tools.checking.ignored_paths import walk_files  # noqa: E402
from sushicore.tools.checking.source_file import SourceFile, read_files  # noqa: E402

K_DEFAULT_SCANNED = ("modules/**/*.hpp", "modules/**/*.cpp", "tests/**/*.cpp", "tests/**/*.hpp")
K_PUBLIC_FOLDER = "/include/"
K_INCLUDE = re.compile(r'^\s*#\s*include\s*(?:<([^>]+)>|"([^"]+)")')
# A line comment or a block comment; the alternation makes a `/*` inside a line comment harmless.
K_COMMENT = re.compile(r"//[^\n]*|/\*.*?\*/", re.DOTALL)
K_NOT_NEWLINE = re.compile(r"[^\n]")


@dataclass(frozen=True, slots=True)
class UmbrellaLayout:
    """Holds the umbrella settings of one repository: root-relative paths, glob patterns and include spellings."""

    headers: tuple[str, ...] = ()
    include_names: tuple[str, ...] = ()
    users: tuple[str, ...] = ()
    scanned: tuple[str, ...] = K_DEFAULT_SCANNED
    public: tuple[str, ...] = ()
    excluded: tuple[str, ...] = ()


K_LAYOUT = UmbrellaLayout(
    tuple(getattr(settings, "K_UMBRELLA_HEADERS", ())),
    tuple(getattr(settings, "K_UMBRELLA_INCLUDE_NAMES", ())),
    tuple(getattr(settings, "K_UMBRELLA_USERS", ())),
    tuple(getattr(settings, "K_UMBRELLA_SCANNED", K_DEFAULT_SCANNED)),
    tuple(getattr(settings, "K_UMBRELLA_PUBLIC", ())),
    tuple(getattr(settings, "K_UMBRELLA_EXCLUDED", ())),
)


@dataclass(frozen=True, slots=True)
class Include:
    """Holds one include directive of a source file."""

    path: Path
    line: int
    target: str


@dataclass(frozen=True, slots=True)
class UmbrellaTree:
    """Holds what the shell read of one repository: its layout, the scanned files, the umbrellas and the public headers.

    `public` holds the root-relative path of each public header; `root` turns a source's path into one.
    """

    root: Path
    layout: UmbrellaLayout
    scanned: tuple[SourceFile, ...]
    umbrellas: tuple[SourceFile, ...]
    public: tuple[str, ...]


def blank_comments(text: str) -> str:
    """Returns the text with comments turned into spaces; offsets and newlines stay."""
    return K_COMMENT.sub(lambda found: K_NOT_NEWLINE.sub(" ", found.group()), text)


def includes_of(source: SourceFile) -> Iterator[Include]:
    """Yields every include directive of a file outside its comments."""
    for number, line in enumerate(blank_comments(source.text).splitlines(), start=1):
        if match := K_INCLUDE.match(line):
            yield Include(source.path, number, match.group(1) or match.group(2))


def glob_regex(pattern: str) -> re.Pattern[str]:
    """Returns the regular expression of a root-relative glob: `**/` spans folders, `*` and `?` stay in one."""
    parts: list[str] = []
    index = 0
    while index < len(pattern):
        if pattern.startswith("**/", index):
            parts.append("(?:.*/)?")
            index += 3
        elif pattern.startswith("**", index):
            parts.append(".*")
            index += 2
        elif pattern[index] == "*":
            parts.append("[^/]*")
            index += 1
        elif pattern[index] == "?":
            parts.append("[^/]")
            index += 1
        else:
            parts.append(re.escape(pattern[index]))
            index += 1
    return re.compile("".join(parts))


def matches_any(patterns: Iterable[str], relative: str) -> bool:
    """Returns whether a root-relative path matches one of the glob patterns."""
    return any(glob_regex(pattern).fullmatch(relative) for pattern in patterns)


def public_tail(relative: str) -> str:
    """Returns the part of a public header's path after its first `/include/`, or the whole path without one."""
    _, found, tail = relative.partition(K_PUBLIC_FOLDER)
    return tail if found else relative


def resolve(tree: UmbrellaTree, target: str) -> str | None:
    """Returns the public header an include spelling names, or None when no public header has that tail."""
    return next((relative for relative in tree.public if public_tail(relative) == target), None)


def relative_path(tree: UmbrellaTree, path: Path) -> str:
    """Returns the root-relative, forward-slash path of a file below the tree's root."""
    return path.relative_to(tree.root).as_posix()


def rule_umbrella_user(tree: UmbrellaTree) -> Iterator[Issue]:
    """Yields an issue for each include of a listed umbrella name in a scanned file that is not an umbrella user.

    An umbrella header itself is left to rule_umbrella_nested.
    """
    names = set(tree.layout.include_names)
    umbrellas = {source.path for source in tree.umbrellas}
    for source in tree.scanned:
        if source.path in umbrellas or matches_any(tree.layout.users, relative_path(tree, source.path)):
            continue
        for include in includes_of(source):
            if include.target in names:
                yield Issue(include.path, include.line,
                            f"includes the umbrella {include.target}; only a listed umbrella user may")


def rule_umbrella_excluded(tree: UmbrellaTree) -> Iterator[Issue]:
    """Yields an issue for each include in an umbrella of a public header the repository lists as excluded."""
    for umbrella in tree.umbrellas:
        for include in includes_of(umbrella):
            header = resolve(tree, include.target)
            if header is not None and matches_any(tree.layout.excluded, header):
                yield Issue(include.path, include.line, f"the umbrella includes {include.target}, an excluded header")


def rule_umbrella_nested(tree: UmbrellaTree) -> Iterator[Issue]:
    """Yields an issue for each include in an umbrella of a listed umbrella name."""
    names = set(tree.layout.include_names)
    for umbrella in tree.umbrellas:
        for include in includes_of(umbrella):
            if include.target in names:
                yield Issue(include.path, include.line, f"the umbrella includes the umbrella {include.target}")


def rule_umbrella_missing(tree: UmbrellaTree) -> Iterator[Issue]:
    """Yields an issue for each public header, neither excluded nor an umbrella, that no umbrella includes."""
    included = {include.target for umbrella in tree.umbrellas for include in includes_of(umbrella)}
    own = set(tree.layout.headers)
    for relative in tree.public:
        if relative in own or matches_any(tree.layout.excluded, relative):
            continue
        if public_tail(relative) not in included:
            yield Issue(tree.root / relative, 1, f"no umbrella includes {public_tail(relative)}")


def _read_matching(root: Path, patterns: tuple[str, ...]) -> list[Path]:
    """Returns each file below the root whose root-relative path matches a pattern, in path order."""
    return [path for path in walk_files(root) if matches_any(patterns, path.relative_to(root).as_posix())]


def _read_repository(root: Path, layout: UmbrellaLayout) -> UmbrellaTree:
    """Reads one repository's scanned files, umbrellas and public header paths; the only reader of the disk here."""
    public = tuple(path.relative_to(root).as_posix() for path in _read_matching(root, layout.public))
    return UmbrellaTree(
        root, layout,
        read_files(_read_matching(root, layout.scanned), lambda _: True),
        read_files([root / name for name in layout.headers], Path.is_file),
        public,
    )


def collect(paths: list[Path]) -> Iterable[UmbrellaTree]:
    """Returns the umbrella tree of each given repository; none when the settings list no umbrella."""
    if not K_LAYOUT.headers:
        return []
    return [_read_repository(path, K_LAYOUT) for path in paths if path.is_dir()]


K_CHECKER = Checker(
    description="Checks the umbrella-header rule: who includes an umbrella, what one holds and what it lacks.",
    collect=collect,
    rules={
        "rule_umbrella_user": rule_umbrella_user,
        "rule_umbrella_excluded": rule_umbrella_excluded,
        "rule_umbrella_nested": rule_umbrella_nested,
        "rule_umbrella_missing": rule_umbrella_missing,
    },
)

if __name__ == "__main__":
    sys.exit(run(K_CHECKER))
